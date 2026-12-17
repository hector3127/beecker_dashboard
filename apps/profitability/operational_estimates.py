"""Versioned operational source, separate from legacy formulas and KO claims."""

import hashlib
import json
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.profitability.models import (
    OperationalEstimateImport,
    OperationalEstimateRow,
    SourceSnapshot,
)
from core.exceptions import DashboardError
from core.utils.text import normalize_name

NAME = "Estimacion_operativa"
START = date(2026, 1, 1)
NUMBERS = {
    "Budget": "budget_hours",
    "Burn": "burn_hours",
    ".000 Ops": "investment_ops_hours",
    ".000 Com": "investment_commercial_hours",
    ".000 PRD": "investment_product_hours",
    "ETC": "balance_hours",
}
DATES = {
    "Plan Start": "plan_start",
    "Plan Finish": "plan_finish",
    "Actual Start": "actual_start",
    "Actual Finish": "actual_finish",
}
TEXT = {
    "Project ID": "project_id",
    "Client": "account",
    "Project Name": "name",
    "Service": "service",
    "Delivery Manager": "manager",
    "Versión Calculadora": "calculator_version",
    "Stage": "stage",
}
REQUIRED = {"Project ID", "Client", "Project Name", *NUMBERS, *DATES}


def key(value):
    """Exact normalized names; do not remove countries or project suffixes."""
    return " ".join(normalize_name(str(value or "")).split())


def parse_number(value):
    """Preserve unknown vs zero; ambiguous separators are never guessed."""
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        result = Decimal(str(value).strip())
        return float(result) if result.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def parse_day(value):
    """Sheets serials or explicit local/ISO dates, without date inference."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            result = (datetime(1899, 12, 30) + timedelta(days=value)).date()
            return result if 1900 <= result.year <= 2100 else None
        except (OverflowError, ValueError):
            return None
    for pattern in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value).strip(), pattern).date()
        except ValueError:
            pass
    return None


def parsed_rows(rows):
    """Keep source errors and duplicates without choosing a version."""
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], list):
        raise DashboardError(f"{NAME}: encabezados pendientes o inválidos.")
    headers = [str(h).strip() for h in rows[0]]
    if any(headers.count(h) != 1 for h in REQUIRED):
        raise DashboardError(f"{NAME}: faltan encabezados únicos requeridos.")
    result = []
    for number, row in enumerate(rows[1:], 2):
        if not isinstance(row, list):
            raise DashboardError(f"{NAME}: fila {number} inválida.")
        if not any(value not in (None, "") for value in row):
            continue
        raw = dict(zip(headers, row, strict=False))
        values = {
            field: str(raw.get(header) or "").strip()
            for header, field in TEXT.items()
        }
        pid = values["project_id"]
        if not pid or pid == "Project ID" or len(pid) > 255:
            raise DashboardError(
                f"{NAME}: Project ID inválido en fila {number}."
            )
        if len(values["account"]) > 255:
            raise DashboardError(f"{NAME}: cuenta inválida en fila {number}.")
        issues = []
        for header, value in raw.items():
            if isinstance(value, str) and value.strip().startswith("#"):
                issues.append({"field": header, "reason": "source_error"})
        for header, field in NUMBERS.items():
            value = parse_number(raw.get(header))
            if value is None or (field != "balance_hours" and value < 0):
                value = None
                issues.append({"field": header, "reason": "hours_pending"})
            values[field] = value
        dates = []
        for header, field in DATES.items():
            day = parse_day(raw.get(header))
            values[field] = day.isoformat() if day else None
            if day:
                dates.append(day)
            elif raw.get(header) not in (None, ""):
                issues.append({"field": header, "reason": "date_pending"})
        # Unknown dates stay visible instead of discarding a project.
        uncertain = any(i["reason"] == "date_pending" for i in issues)
        in_scope = not dates or max(dates) >= START or uncertain
        result.append(
            {
                "source_row": number,
                "project_id": pid,
                "account": values["account"],
                "values": values,
                "issues": issues,
                "in_scope": in_scope,
            }
        )
    if not result:
        raise DashboardError(
            f"{NAME}: no hay proyectos; se conserva la copia válida."
        )
    counts = Counter(key(r["project_id"]) for r in result)
    for row in result:
        if counts[key(row["project_id"])] > 1:
            row["issues"].append(
                {"field": "Project ID", "reason": "duplicate_project"}
            )
    return result


@transaction.atomic
def import_estimates(rows):
    """Replace current observation atomically and retain previous revisions."""
    parsed = parsed_rows(rows)
    fingerprint = hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()
    previous = (
        SourceSnapshot.objects.select_for_update().filter(pk=NAME).first()
    )
    revision = (
        previous.revision
        + int(previous.fingerprint != fingerprint or bool(previous.error))
        if previous
        else 1
    )
    source, _ = SourceSnapshot.objects.update_or_create(
        pk=NAME,
        defaults={
            "rows": rows,
            "revision": revision,
            "fingerprint": fingerprint,
            "synced_at": timezone.now(),
            "error": "",
        },
    )
    observation, created = OperationalEstimateImport.objects.get_or_create(
        source=source,
        revision=revision,
        defaults={"rows": rows, "fingerprint": fingerprint},
    )
    if created:
        OperationalEstimateRow.objects.bulk_create(
            [
                OperationalEstimateRow(observation=observation, **row)
                for row in parsed
            ]
        )
    return source


def status():
    """Nonpersonal source metadata for the new module only."""
    source = SourceSnapshot.objects.filter(pk=NAME).first()
    return {
        "name": NAME,
        "url": (
            "https://docs.google.com/spreadsheets/d/"
            + quote(settings.GOOGLE_SPREADSHEET_ID, safe="")
            + "/edit#range="
            + quote("'Estimacion_operativa'!A1:AJ", safe="")
        )
        if settings.GOOGLE_SPREADSHEET_ID
        else None,
        "available": bool(source and not source.error),
        "revision": source.revision if source else None,
        "synced_at": source.synced_at.isoformat() if source else None,
        "error": source.error
        if source
        else "Concentrado operativo pendiente de importar.",
    }


def same_account(left, right):
    """Join only exact names or existing explicit catalog aliases."""
    if key(left) == key(right):
        return True
    from apps.datastore.models import ClientAlias

    aliases = dict(
        ClientAlias.objects.filter(key__in=[key(left), key(right)]).values_list(
            "key", "client_id"
        )
    )
    return bool(
        aliases.get(key(left))
        and aliases.get(key(left)) == aliases.get(key(right))
    )


def account_estimates(account, project_id=""):
    """No sum or latest-version guess for duplicate IDs; no period proration."""
    meta = status()
    if not meta["available"]:
        return {"source": meta, "projects": [], "available": False}
    entries = OperationalEstimateRow.objects.filter(
        observation__source_id=NAME, observation__revision=meta["revision"]
    ).select_related("observation")
    if project_id:
        entries = entries.filter(project_id__iexact=project_id)
    groups = {}
    for entry in entries.order_by("project_id", "source_row"):
        if not entry.in_scope or not same_account(entry.account, account):
            continue
        groups.setdefault(key(entry.project_id), []).append(entry)
    result = []
    for group in groups.values():
        duplicate = len(group) > 1 or any(
            issue["reason"] == "duplicate_project"
            for e in group
            for issue in e.issues
        )
        result.append(
            {
                "id": group[0].project_id,
                "values": None if duplicate else group[0].values,
                "pending": duplicate or any(e.issues for e in group),
                "reason": "Project ID repetido: confirmar la fila oficial."
                if duplicate
                else "",
                "rows": [
                    {"row": e.source_row, "issues": e.issues} for e in group
                ],
                "revision": meta["revision"],
                "baseline_approved": None,
            }
        )
    if SourceSnapshot.objects.get(pk=NAME).revision != meta["revision"]:
        return {"source": status(), "projects": [], "available": False}
    return {"source": meta, "projects": result, "available": True}

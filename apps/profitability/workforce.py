"""Read-only HR import. No payroll calculations or legacy catalog writes."""

import hashlib
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.datastore.models import ClockifyTimeEntry, Person, PersonAlias
from apps.profitability.models import (
    EmploymentPeriod,
    SourceSnapshot,
    WorkforceChange,
    WorkforcePerson,
)
from core.exceptions import DashboardError
from core.sheets.client import build_sheets_service
from core.sheets.factory import get_credentials
from core.sheets.read_cache import SheetReadCache
from core.sheets.repository import GoogleSheetRepository
from core.utils.text import normalize_name

START = date(2026, 1, 1)
HEADERS = {
    "Vigente": [
        "NOMBRE",
        "SUBDEPARTAMENTO",
        "PUESTO",
        "BANDA SALARIAL",
        "FECHA DE ULTIMO AUMENTO",
        "FECHA DE ALTA",
    ],
    "No vigente": ["NOMBRE", "FECHA DE ALTA", "FECHA DE BAJA"],
    "Aumentos de banda": [
        "NOMBRE",
        "BANDA SALARIAL",
        "FECHA DE EFECTIVIZACIÓN",
    ],
    "Movimientos": [
        "Nombre",
        "Sub-departamento origen",
        "Puesto anterior",
        "Banda salarial anterior",
        "Jefe inmediato anterior",
        "Departamento destino",
        "Sub-departamento destino",
        "Nuevo puesto",
        "Jefe inmediato",
        "Banda nuevo puesto",
        "Fecha de cambio",
    ],
}
REQUEST_STATES = {
    "en pausa": "paused",
    "cancelado": "cancelled",
    "en proceso": "pending",
}


def key(value: Any) -> str:
    """Match complete names; never infer a match from a partial name."""
    return " ".join(normalize_name(str(value or "")).split())


def header_key(value: Any) -> str:
    """Match headers without accents, spaces or punctuation."""
    return "".join(c for c in key(value) if c.isalnum())


def source_name(spreadsheet_id: str) -> str:
    """Namespace HR snapshots by their configured workbook ID."""
    return f"Planilla Master:{spreadsheet_id}"


def parse_date(value: Any, origin: str) -> date:
    """Sheets serials and unambiguous local/ISO dates; no guessed dates."""
    result = None
    if isinstance(value, (float, int)) and not isinstance(value, bool):
        try:
            result = (datetime(1899, 12, 30) + timedelta(days=value)).date()
        except (OverflowError, ValueError):
            pass
    elif isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
            try:
                result = datetime.strptime(value.strip(), fmt).date()
                break
            except ValueError:
                continue
    if result is None or not 1900 <= result.year <= 2100:
        raise DashboardError(f"{origin}: fecha inválida o sin vigencia.")
    return result


def read_workforce(spreadsheet_id: str) -> dict[str, Any]:
    """Use the existing service account with a strictly read-only scope."""
    credentials = get_credentials(settings.GOOGLE_CREDENTIALS_FILE).with_scopes(
        ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    )
    repository = GoogleSheetRepository(
        build_sheets_service(credentials),
        spreadsheet_id,
        SheetReadCache(spreadsheet_id, 0),
    )
    missing = [name for name in HEADERS if not repository.sheet_exists(name)]
    if missing:
        raise DashboardError(
            "Planilla Máster: faltan pestañas: " + ", ".join(missing)
        )
    repository.prefetch(HEADERS)
    return {name: repository.read_values(name) for name in HEADERS}


def clockify_candidates() -> dict[str, set[str]]:
    """Only persisted exact names and established aliases provide IDs."""
    candidates: dict[str, set[str]] = defaultdict(set)
    entries = (
        ClockifyTimeEntry.objects.filter(month__gte=START)
        .exclude(user_id="")
        .values_list("user_name", "user_id")
        .distinct()
    )
    people = Person.objects.exclude(clockify_user_id="").values_list(
        "name", "clockify_user_id"
    )
    aliases = PersonAlias.objects.exclude(
        person__clockify_user_id=""
    ).values_list("key", "person__clockify_user_id")
    from apps.profitability.workforce_identities import evidence_candidates

    for name, user_id in [*entries, *people, *aliases, *evidence_candidates()]:
        if key(name):
            candidates[key(name)].add(user_id)
    return candidates


def workforce_fingerprint(sheets, candidates, people):
    """One identity for HR rows and their complete Clockify candidate sets."""
    return hashlib.sha256(
        json.dumps(
            {
                "sheets": sheets,
                "links": {
                    person_key: sorted(candidates.get(person_key, set()))
                    for person_key in people
                },
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def prepare_workforce(sheets: dict[str, Any]) -> dict[str, Any]:
    """Validate every tab before publishing a complete independent revision."""
    people: dict[str, Any] = {}
    periods = []
    changes = []
    for sheet, headers in HEADERS.items():
        rows = sheets.get(sheet)
        if (
            not isinstance(rows, list)
            or not rows
            or not isinstance(rows[0], list)
        ):
            raise DashboardError(
                f"Planilla Máster: {sheet} no tiene encabezados."
            )
        actual = [header_key(v) for v in rows[0]]
        wanted = [header_key(v) for v in headers]
        if any(actual.count(v) != 1 for v in wanted):
            raise DashboardError(
                f"Planilla Máster: cambió el esquema de {sheet}."
            )
        columns = [actual.index(v) for v in wanted]
        count = 0
        for number, raw in enumerate(rows[1:], 2):
            if not isinstance(raw, list):
                raise DashboardError(
                    f"{sheet}, fila {number}: registro inválido."
                )
            if not any(str(v).strip() for v in raw if v is not None):
                continue
            values = [raw[c] if len(raw) > c else "" for c in columns]
            origin = f"{sheet}, fila {number}"
            name = " ".join(str(values[0] or "").split())
            person_key = key(name)
            if not person_key or name.startswith("#") or len(name) > 255:
                raise DashboardError(f"{origin}: falta un nombre válido.")
            if any(
                str(v).startswith(("#REF!", "#N/A", "#VALUE!", "#DIV/0!"))
                for v in values
            ):
                raise DashboardError(
                    f"{origin}: la fuente contiene un error de cálculo."
                )
            if any(len(str(v)) > 255 for v in values):
                raise DashboardError(
                    f"{origin}: un campo supera la longitud admitida."
                )
            people.setdefault(person_key, {"name": name, "issues": []})
            record = {
                "key": person_key,
                "source_sheet": sheet,
                "source_row": number,
            }
            if sheet in ("Vigente", "No vigente"):
                current = sheet == "Vigente"
                start = parse_date(values[5] if current else values[1], origin)
                end = None if current else parse_date(values[2], origin)
                if end and end < start:
                    raise DashboardError(f"{origin}: la baja precede al alta.")
                band_since = parse_date(values[4], origin) if current else None
                if band_since and band_since < start:
                    people[person_key]["issues"].append("band_date_before_hire")
                periods.append(
                    {
                        **record,
                        "start": start,
                        "end": end,
                        "current": current,
                        "in_scope": end is None or end >= START,
                        "department": str(values[1] or "") if current else "",
                        "job": str(values[2] or "") if current else "",
                        "band": str(values[3] or "") if current else "",
                        "band_since": band_since,
                    }
                )
                if current and not all(
                    str(v or "").strip() for v in values[1:4]
                ):
                    people[person_key]["issues"].append(
                        "incomplete_current_assignment"
                    )
            else:
                is_raise = sheet == "Aumentos de banda"
                moment = values[2] if is_raise else values[10]
                status = REQUEST_STATES.get(key(moment), "effective")
                effective = (
                    parse_date(moment, origin)
                    if status == "effective"
                    else None
                )
                issues = []
                if not is_raise:
                    if not values[2]:
                        issues.append("missing_previous_job")
                    if not values[7]:
                        issues.append("missing_new_job")
                changes.append(
                    {
                        **record,
                        "kind": "band" if is_raise else "movement",
                        "status": status,
                        "effective": effective,
                        "previous_department": ""
                        if is_raise
                        else str(values[1] or ""),
                        "previous_job": ""
                        if is_raise
                        else str(values[2] or ""),
                        "previous_band": ""
                        if is_raise
                        else str(values[3] or ""),
                        "department": "" if is_raise else str(values[5] or ""),
                        "subdepartment": ""
                        if is_raise
                        else str(values[6] or ""),
                        "job": "" if is_raise else str(values[7] or ""),
                        "band": str(values[1] or "")
                        if is_raise
                        else str(values[9] or ""),
                        "issues": issues,
                    }
                )
            count += 1
        if not count and sheet == "Vigente":
            raise DashboardError(
                "Planilla Máster: Vigente está vacía; "
                "se conserva la copia anterior."
            )
    for person_key, person in people.items():
        current = [
            p for p in periods if p["key"] == person_key and p["current"]
        ]
        if len(current) > 1:
            person["issues"].append("multiple_current_periods")
        for period in current:
            events = [
                c
                for c in changes
                if c["key"] == person_key
                and c["status"] == "effective"
                and c["effective"] >= period["start"]
            ]
            if events:
                latest_day = max(c["effective"] for c in events)
                latest_bands = {
                    key(c["band"])
                    for c in events
                    if c["effective"] == latest_day
                }
                if latest_bands != {key(period["band"])} and (
                    not period["band_since"]
                    or period["band_since"] <= latest_day
                ):
                    person["issues"].append("current_band_history_mismatch")
    return {"people": people, "periods": periods, "changes": changes}


@transaction.atomic
def save_workforce(
    spreadsheet_id: str, sheets: dict[str, Any]
) -> dict[str, Any]:
    """Publish four tabs atomically, retaining removed rows as evidence."""
    plan = prepare_workforce(sheets)
    candidates = clockify_candidates()
    reverse: dict[str, set[str]] = defaultdict(set)
    for person_key in plan["people"]:
        for candidate in candidates.get(person_key, set()):
            reverse[candidate].add(person_key)
    fingerprint = workforce_fingerprint(sheets, candidates, plan["people"])
    source = (
        SourceSnapshot.objects.select_for_update()
        .filter(pk=source_name(spreadsheet_id))
        .first()
    )
    revision = (
        source.revision
        + int(source.fingerprint != fingerprint or bool(source.error))
        if source
        else 1
    )
    source, _ = SourceSnapshot.objects.update_or_create(
        name=source_name(spreadsheet_id),
        defaults={
            "rows": sheets,
            "fingerprint": fingerprint,
            "revision": revision,
            "synced_at": timezone.now(),
            "error": "",
        },
    )
    WorkforcePerson.objects.filter(source=source).update(present=False)
    EmploymentPeriod.objects.filter(person__source=source).update(present=False)
    WorkforceChange.objects.filter(person__source=source).update(present=False)
    saved = {}
    for person_key, person in plan["people"].items():
        ids = sorted(candidates.get(person_key, set()))
        ambiguous = len(ids) > 1 or any(len(reverse[v]) > 1 for v in ids)
        status = "ambiguous" if ambiguous else "matched" if ids else "unmatched"
        saved[person_key], _ = WorkforcePerson.objects.update_or_create(
            source=source,
            key=person_key,
            defaults={
                **person,
                "present": True,
                "clockify_user_id": ids[0] if status == "matched" else "",
                "link_status": status,
                "candidates": ids,
            },
        )
    for model, records in (
        (EmploymentPeriod, plan["periods"]),
        (WorkforceChange, plan["changes"]),
    ):
        for record in records:
            values = dict(record)
            person_key = values.pop("key")
            sheet, row = values.pop("source_sheet"), values.pop("source_row")
            model.objects.update_or_create(
                person=saved[person_key],
                source_sheet=sheet,
                source_row=row,
                defaults={**values, "present": True},
            )
    return workforce_summary(source)


def workforce_summary(source: SourceSnapshot) -> dict[str, Any]:
    """Operational counts only; do not expose employee details in logs."""
    people = WorkforcePerson.objects.filter(source=source, present=True)
    periods = EmploymentPeriod.objects.filter(
        person__source=source, present=True
    )
    changes = WorkforceChange.objects.filter(
        person__source=source, present=True
    )
    return {
        "revision": source.revision,
        "calculation_from": START.isoformat(),
        "people": people.count(),
        "current": periods.filter(current=True).count(),
        "former_periods": periods.filter(current=False).count(),
        "periods_in_scope": periods.filter(in_scope=True).count(),
        "effective_changes": changes.filter(status="effective").count(),
        "unexecuted_changes": changes.exclude(status="effective").count(),
        "matched": people.filter(link_status="matched").count(),
        "unmatched": people.filter(link_status="unmatched").count(),
        "ambiguous": people.filter(link_status="ambiguous").count(),
        "people_with_issues": people.exclude(issues=[]).count(),
        "changes_with_issues": changes.exclude(issues=[]).count(),
    }

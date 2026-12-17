"""Commercial evidence from the available extract, without inventing sales."""

import hashlib
import json
from decimal import Decimal
from urllib.parse import quote

from django.conf import settings
from django.db import transaction

from apps.datastore.models import SheetSnapshot
from apps.portal.services.revenue import REVENUE_STATUSES
from apps.profitability.models import (
    CommercialImport,
    CommercialRow,
    SourceSnapshot,
)
from apps.profitability.operational_estimates import (
    START,
    key,
    parse_day,
    parse_number,
    same_account,
)
from core.exceptions import DashboardError

NAME = "Comercial:DataRevenue"
FIELDS = {
    "Status": "status",
    "Cliente": "account",
    "Nombre de la oportunidad": "opportunity",
    "Service Type": "service",
    "Project ID": "project_id",
    "Horas vendidas": "reported_hours",
    "Fecha Revenue Ajustado": "revenue_date",
    "USD Global Adj": "reported_revenue_usd",
    "Gross Margin Comercial": "reported_margin",
}
MISSING = [
    "original_sale_price",
    "original_currency",
    "commercial_cost",
    "discounts",
    "official_opportunity_id",
    "approved_original_baseline",
    "sold_hours_granularity",
]


def fingerprint(rows):
    """Hash the exact local source, without mutating or normalizing it."""
    return hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def parsed_rows(rows):
    """Read explicit source fields; no sum of monthly rows is a sale price."""
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], list):
        raise DashboardError("DataRevenue: no hay encabezados válidos.")
    headers = [str(h).strip() for h in rows[0]]
    if any(headers.count(h) != 1 for h in FIELDS):
        raise DashboardError(
            "DataRevenue: faltan encabezados comerciales únicos."
        )
    result = []
    for number, row in enumerate(rows[1:], 2):
        if not isinstance(row, list):
            raise DashboardError(f"DataRevenue: fila {number} inválida.")
        raw = dict(zip(headers, row, strict=False))
        state = str(raw.get("Status") or "").strip().casefold()
        if state not in REVENUE_STATUSES:
            continue
        values = {field: raw.get(label) for label, field in FIELDS.items()}
        for field in (
            "account",
            "opportunity",
            "project_id",
            "service",
            "status",
        ):
            values[field] = str(values[field] or "").strip()
        if any(
            key(values[f])
            in {"total", "subtotal", "grand total", "total general"}
            for f in ("account", "opportunity", "project_id")
        ):
            continue
        issues = []
        for label, value in raw.items():
            if isinstance(value, str) and value.startswith("#"):
                issues.append({"field": label, "reason": "source_error"})
        for field in ("reported_hours", "reported_revenue_usd"):
            values[field] = parse_number(values[field])
        if (
            values["reported_hours"] is not None
            and values["reported_hours"] < 0
        ):
            values["reported_hours"] = None
        margin_raw = raw.get("Gross Margin Comercial")
        # A numeric Sheets percentage is a fraction; explicit % text is points.
        margin = parse_number(
            margin_raw.rstrip("%")
            if isinstance(margin_raw, str) and margin_raw.endswith("%")
            else margin_raw
        )
        values["reported_margin"] = (
            float(
                Decimal(str(margin))
                * (
                    1
                    if isinstance(margin_raw, str) and margin_raw.endswith("%")
                    else 100
                )
            )
            if margin is not None
            else None
        )
        if (
            values["reported_margin"] is not None
            and values["reported_margin"] > 100
        ):
            issues.append(
                {"field": "Gross Margin Comercial", "reason": "out_of_range"}
            )
        day = parse_day(values["revenue_date"])
        values["revenue_date"] = day.isoformat() if day else None
        if not day:
            issues.append(
                {"field": "Fecha Revenue Ajustado", "reason": "date_pending"}
            )
        for field in ("reported_hours", "reported_margin"):
            if values[field] is None:
                issues.append({"field": field, "reason": "value_pending"})
        if not values["opportunity"] or not values["account"]:
            issues.append(
                {"field": "opportunity", "reason": "identity_pending"}
            )
        if any(
            len(values[f]) > limit
            for f, limit in (
                ("account", 255),
                ("project_id", 255),
                ("opportunity", 500),
            )
        ):
            raise DashboardError(
                f"DataRevenue: identidad inválida en fila {number}."
            )
        if key(values["project_id"]) in {
            "",
            "tbd",
            "(no value)",
            "no value",
            "viáticos",
            "viaticos",
        }:
            issues.append({"field": "Project ID", "reason": "project_pending"})
        result.append(
            {
                "source_row": number,
                "project_id": values["project_id"],
                "account": values["account"],
                "opportunity": values["opportunity"],
                "values": values,
                "issues": issues,
                "in_scope": day is None or day >= START,
            }
        )
    if not result:
        raise DashboardError(
            "DataRevenue: no hay registros comerciales válidos."
        )
    return result


@transaction.atomic
def capture():
    """Snapshot the existing local extract without changing shared sources."""
    saved = SheetSnapshot.objects.filter(name="DataRevenue").first()
    if saved is None:
        raise DashboardError("DataRevenue pendiente de sincronizar.")
    parsed = parsed_rows(saved.rows)
    digest = fingerprint(saved.rows)
    previous = (
        SourceSnapshot.objects.select_for_update().filter(pk=NAME).first()
    )
    revision = (
        previous.revision
        + int(previous.fingerprint != digest or bool(previous.error))
        if previous
        else 1
    )
    source, _ = SourceSnapshot.objects.update_or_create(
        pk=NAME,
        defaults={
            "rows": saved.rows,
            "fingerprint": digest,
            "revision": revision,
            "synced_at": saved.synced_at,
            "error": "",
        },
    )
    observation, created = CommercialImport.objects.get_or_create(
        source=source, revision=revision, defaults={"rows": saved.rows}
    )
    if created:
        CommercialRow.objects.bulk_create(
            [CommercialRow(observation=observation, **row) for row in parsed]
        )
    return source


def status():
    """Publish origin age, missing fields and stale-capture state."""
    source = SourceSnapshot.objects.filter(pk=NAME).first()
    stamp = (
        SheetSnapshot.objects.filter(name="DataRevenue")
        .values_list("synced_at", flat=True)
        .first()
    )
    stale = bool(source and stamp != source.synced_at)
    return {
        "name": "DataRevenue",
        "revision": source.revision if source else None,
        "synced_at": source.synced_at.isoformat() if source else None,
        "available": bool(source and not source.error and not stale),
        "error": (
            source.error
            if source
            else "Referencia comercial pendiente de importar."
        )
        or (
            "DataRevenue cambió; referencia comercial pendiente de actualizar."
            if stale
            else ""
        ),
        "missing_fields": MISSING,
        "url": (
            "https://docs.google.com/spreadsheets/d/"
            + quote(settings.GOOGLE_SPREADSHEET_ID, safe="")
            + "/edit#range=DataRevenue!A1:I"
        )
        if settings.GOOGLE_SPREADSHEET_ID
        else None,
    }


def reference(account, project_id=""):
    """Exact project/account evidence and consensus margins, never averages."""
    meta = status()
    blank = {
        "revenue": None,
        "hours": None,
        "cost": None,
        "margin": None,
        "complete": False,
    }
    empty = {
        "available": False,
        "source": meta,
        "opportunities": [],
        "comparison": blank,
    }
    if not meta["available"]:
        return empty
    rows = [
        r
        for r in CommercialRow.objects.filter(
            observation__source_id=NAME,
            observation__revision=meta["revision"],
            in_scope=True,
        ).order_by("source_row")
        if same_account(r.account, account)
    ]
    groups = {}
    for row in rows:
        groups.setdefault(key(row.opportunity), []).append(row)
    result = []
    for group in groups.values():
        selected = [
            r
            for r in group
            if not project_id or key(r.project_id) == key(project_id)
        ]
        if not selected:
            continue
        margins = {r.values["reported_margin"] for r in group}
        margin = (
            next(iter(margins))
            if len(margins) == 1 and None not in margins
            else None
        )
        if margin is not None and margin > 100:
            margin = None
        pids = sorted({r.project_id for r in group if r.project_id})
        unassigned = any(
            any(
                i["reason"]
                in {"project_pending", "identity_pending", "date_pending"}
                for i in r.issues
            )
            for r in group
        )
        reasons = [
            "Horas vendidas: confirmar si son totales o de cada mensualidad."
        ]
        if len(margins) != 1 or None in margins or margin is None:
            reasons.append(
                "Margen comercial ausente o contradictorio entre filas."
            )
        if len(pids) != 1 or unassigned:
            reasons.append(
                "Oportunidad compartida o con vínculos pendientes; "
                "no se reparte su venta al proyecto."
            )
        result.append(
            {
                "name": selected[0].opportunity,
                "official_id": None,
                "project_ids": pids,
                "reported_margin": margin,
                "reported_hours_values": sorted(
                    {
                        r.values["reported_hours"]
                        for r in selected
                        if r.values["reported_hours"] is not None
                    }
                ),
                "row_count": len(selected),
                "rows": [
                    {
                        "row": r.source_row,
                        "values": r.values,
                        "issues": r.issues,
                    }
                    for r in selected
                ],
                "reasons": reasons,
                "project_margin": margin
                if len(pids) == 1 and not unassigned
                else None,
            }
        )
    comparison = {**blank}
    if project_id and len(result) == 1:
        comparison["margin"] = result[0]["project_margin"]
    latest = status()
    if latest["revision"] != meta["revision"] or not latest["available"]:
        return {
            **empty,
            "source": {
                **latest,
                "error": latest["error"]
                or "Las fuentes cambiaron; vuelve a consultar.",
            },
        }
    return {
        "available": True,
        "source": meta,
        "opportunities": result,
        "comparison": comparison,
    }

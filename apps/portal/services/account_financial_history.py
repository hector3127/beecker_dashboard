"""Monthly account presentation from existing financial evidence, without DM."""

from calendar import monthrange
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from apps.datastore.models import ClockifyMonthSync
from apps.portal.services.account_cost_scope import KINDS, cost_scope
from apps.portal.services.account_financial_catalog import (
    account_activity_catalog,
)
from apps.portal.services.account_financial_period import FIRST_DATE
from apps.portal.services.account_hours import project_catalog
from apps.portal.services.account_investment_trace import (
    InvestmentTrace,
    entry_bucket,
)
from apps.portal.services.capacity_cutoff import source_date
from apps.portal.services.executive_period import (
    ExecutivePeriod,
    applied,
    current,
)
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.investment_accounts import is_investment
from apps.portal.services.opportunity_profitability import sold_percent
from apps.portal.services.revenue import REVENUE_STATUSES
from apps.portal.services.revenue_costs import (
    cached_project_cost,
    prepared_cost_scope,
)
from apps.portal.services.roc_allocation import account_scope
from core.utils.dates import to_datetime
from core.utils.text import normalize_name

BUCKETS = ("operational", "commercial", "product", "investment", "unclassified")


def _number(value: Any) -> float | None:
    try:
        amount = Decimal(str(value).replace(",", "").replace("$", "").strip())
    except InvalidOperation:
        return None
    return float(amount) if amount.is_finite() else None


def _cell(month: str) -> dict[str, Any]:
    return {
        "month": month,
        "revenue": None,
        **dict.fromkeys(BUCKETS),
        "cost": None,
        "gross_profit": None,
        "margin": None,
        "partial": False,
        "pending": [],
    }


def _pending(cell: dict[str, Any], message: str) -> None:
    cell["partial"] = True
    if message not in cell["pending"]:
        cell["pending"].append(message)


def _finish(cell: dict[str, Any]) -> None:
    for key in ("revenue", "cost", *BUCKETS):
        if cell[key] is not None:
            cell[key] = round(cell[key], 2)
    if cell["revenue"] is None:
        _pending(cell, "Sin ingresos publicados en DataRevenue para este mes.")
    if cell["cost"] is None:
        _pending(cell, "Costo mensual pendiente de completar.")
    if cell["revenue"] is not None and cell["cost"] is not None:
        cell["gross_profit"] = round(cell["revenue"] - cell["cost"], 2)
        if cell["revenue"] > 0:
            cell["margin"] = round(
                cell["gross_profit"] / cell["revenue"] * 100, 2
            )


def _sold_margin(basis: dict[str, float]) -> float | None:
    """Weight the sold margin of DataRevenue by the revenue of each row."""
    if basis["revenue"] <= 0:
        return None
    return round(basis["profit"] / basis["revenue"] * 100, 2)


def build_history(
    client: str,
    reader: Any,
    catalog: dict[str, Any],
    costs: dict[str, Any],
    synced: set[str],
    cutoff: date,
    *,
    start: date = date(2026, 1, 1),
    end: date = date(2026, 12, 31),
) -> dict[str, Any]:
    """Deduplicate prepared entries and retain missing amounts as pending."""
    if start < FIRST_DATE or end < start or (end - start).days > 1096:
        raise ValueError("Selecciona un periodo válido desde el 01/01/2026.")
    months = [
        f"{year}-{month:02}"
        for year in range(start.year, end.year + 1)
        for month in range(1, 13)
        if start.strftime("%Y-%m")
        <= f"{year}-{month:02}"
        <= end.strftime("%Y-%m")
    ]
    source = reader.read_values("DataRevenue")
    name = normalize_name(client)
    selected = {
        key: item
        for key, item in catalog.items()
        if any(normalize_name(owner) == name for owner in item["accounts"])
    }
    projects: dict[str, Any] = {}
    pending = []
    excluded = []
    trace = InvestmentTrace()
    sold = {"revenue": 0.0, "profit": 0.0}

    def project(pid: str) -> dict[str, Any]:
        return projects.setdefault(
            pid.casefold(),
            {"id": pid, "months": {month: _cell(month) for month in months}},
        )

    for row in source[1:]:
        if len(row) < 8 or normalize_name(str(row[1])) != name:
            continue
        if any(
            str(v).strip().casefold()
            in {"total", "subtotal", "grand total", "total general"}
            for v in row[:7]
        ):
            continue
        if str(row[0]).strip().casefold() not in REVENUE_STATUSES:
            continue
        moment = to_datetime(row[6])
        if moment is None:
            pending.append("Ingreso con fecha pendiente en DataRevenue.")
            continue
        if not start <= moment.date() <= end:
            continue
        pid = str(row[4] or "").strip() or "Sin ID de proyecto"
        selected.setdefault(pid.casefold(), {"id": pid, "accounts": {client}})
        cell = project(pid)["months"][moment.strftime("%Y-%m")]
        amount = _number(row[7])
        if amount is None:
            _pending(cell, "Importe de revenue inválido en DataRevenue.")
            cell.setdefault("revenue_pending", []).append(
                "Importe de revenue inválido en DataRevenue."
            )
        else:
            cell["revenue"] = (cell["revenue"] or 0) + amount
            margin = sold_percent(
                row[8] if len(row) > 8 else None, fractional=True
            )
            if margin is not None:
                sold["revenue"] += amount
                sold["profit"] += amount * margin / 100
        if pid == "Sin ID de proyecto":
            _pending(cell, "Ingreso sin ID de proyecto.")
            cell.setdefault("revenue_pending", []).append(
                "Ingreso sin ID de proyecto."
            )

    seen: dict[str, tuple[str, str, str, float]] = {}
    for key, item in sorted(selected.items()):
        pid = item["id"]
        if pid.upper().endswith(".DM"):
            excluded.append(pid)
            if key in projects:
                for cell in projects[key]["months"].values():
                    cell.update(dict.fromkeys(("cost", *BUCKETS), 0.0))
            continue
        record = project(pid)
        saved = costs.get(key)
        shared = len({normalize_name(owner) for owner in item["accounts"]}) > 1
        if shared and not pid.upper().startswith("ROC."):
            saved = None
        if saved:
            saved = account_scope(saved, pid, client, reader)
        if not saved:
            for cell in record["months"].values():
                _pending(
                    cell,
                    "Vínculo o costo preparado pendiente para este proyecto.",
                )
            continue
        for month, cell in record["months"].items():
            if (
                saved.get("complete")
                and month in synced
                and month <= cutoff.strftime("%Y-%m")
            ):
                cell.update(dict.fromkeys(("cost", *BUCKETS), 0.0))
            else:
                _pending(
                    cell,
                    "Costos parciales: faltan tarifas, cobertura o asignación.",
                )
            if (
                saved.get("stale")
                or saved.get("task_details_complete") is False
            ):
                _pending(
                    cell, "Corte conservado o detalle de tareas pendiente."
                )
        details = saved.get("entry_details", {})
        for entry_id, amount in saved.get("entries", {}).items():
            detail = details.get(entry_id, {})
            month = saved.get("entry_months", {}).get(entry_id)
            if month not in months:
                if month is None:
                    pending.append(f"{pid}: costo sin mes de origen.")
                continue
            cell = record["months"][month]
            day = to_datetime(detail.get("date"))
            if day is not None and not start <= day.date() <= end:
                continue
            if day is None and (
                start > date.fromisoformat(month + "-01")
                or end
                < date(
                    *map(int, month.split("-")),
                    monthrange(*map(int, month.split("-")))[1],
                )
            ):
                _pending(
                    cell,
                    "Costo sin fecha de registro para filtrar el rango exacto.",
                )
                continue
            bucket = entry_bucket(pid, detail)
            if entry_id in seen:
                other, previous_bucket, previous_month, previous_amount = seen[
                    entry_id
                ]
                if (previous_bucket, previous_month, previous_amount) != (
                    bucket,
                    month,
                    amount,
                ):
                    message = (
                        "Registro repetido con datos distintos: "
                        f"{other} y {pid}."
                    )
                    _pending(cell, message)
                    _pending(
                        projects[other.casefold()]["months"][previous_month],
                        message,
                    )
                continue
            seen[entry_id] = (pid, bucket, month, amount)
            trace.add(pid, month, bucket, entry_id, amount, detail)
            cell["cost"] = (cell["cost"] or 0) + amount
            cell[bucket] = (cell[bucket] or 0) + amount
            if bucket == "unclassified":
                _pending(cell, "Inversión sin clasificación única confirmada.")
            if not detail:
                _pending(cell, "Falta el detalle de origen del costo.")
        if not saved.get("complete"):
            for entry_id, detail in details.items():
                month = str(detail.get("date", ""))[:7]
                day = to_datetime(detail.get("date"))
                if (
                    month in record["months"]
                    and entry_id not in seen
                    and day is not None
                    and start <= day.date() <= end
                ):
                    trace.add(
                        pid,
                        month,
                        entry_bucket(pid, detail),
                        entry_id,
                        None,
                        detail,
                    )
            for detail in details.values():
                month = str(detail.get("date", ""))[:7]
                day = to_datetime(detail.get("date"))
                if (
                    month in record["months"]
                    and detail.get("rate") is None
                    and day is not None
                    and start <= day.date() <= end
                ):
                    person = detail.get("person", "persona sin identificar")
                    _pending(
                        record["months"][month],
                        f"Tarifa pendiente: {person}.",
                    )

    totals = []
    for month in months:
        total = _cell(month)
        payroll_cells = []
        zero_cells = []
        revenue_pending = []
        for record in projects.values():
            cell = record["months"][month]
            revenue_pending.extend(
                f"{record['id']}: {text}"
                for text in cell.get("revenue_pending", [])
            )
            snapshot = {
                **cell,
                "pending": list(cell["pending"]),
                "scope_project": record["id"],
            }
            if record["id"] not in excluded:
                (
                    zero_cells if is_investment(record["id"]) else payroll_cells
                ).append(snapshot)
            for key in ("revenue", "cost", *BUCKETS):
                if cell[key] is not None:
                    total[key] = (total[key] or 0) + cell[key]
            for message in cell["pending"]:
                _pending(total, f"{record['id']}: {message}")
            _finish(cell)
            zero_project = is_investment(record["id"])
            cell.update(
                cost_scope(
                    [] if zero_project else [snapshot],
                    [snapshot] if zero_project else [],
                )
            )
            if zero_project:
                cell["payroll"] = 0.0
                cell["payroll_partial"] = False
            else:
                cell["zero_cost"] = 0.0
                cell.update({f"zero_{kind}": 0.0 for kind in KINDS})
                cell["zero_partial"] = False
                cell["zero_pending"] = []
        if month > cutoff.strftime("%Y-%m"):
            _pending(total, "Mes posterior al corte disponible.")
        for message in pending:
            _pending(total, message)
        _finish(total)
        total.update(cost_scope(payroll_cells, zero_cells))
        total["common_pending"] = [*pending, *revenue_pending]
        if total["revenue"] is None:
            total["common_pending"].append(
                "Sin ingresos publicados para este mes."
            )
        if month > cutoff.strftime("%Y-%m"):
            total["common_pending"].append("Mes posterior al corte disponible.")
        totals.append(total)
    return {
        "client": client,
        "year": start.year if start.year == end.year else None,
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "currency": "USD",
        "dm_included": False,
        "cutoff": cutoff.isoformat(),
        "months": totals,
        "projects": [
            {**record, "months": list(record["months"].values())}
            for record in projects.values()
        ],
        "pending": sorted(set(pending)),
        "excluded_dm_ids": sorted(set(excluded)),
        "investment_trace": trace.rows(),
        "sold_basis": {key: round(value, 2) for key, value in sold.items()},
        "sold_margin": _sold_margin(sold),
        "sources": ["DataRevenue", "Clockify × tarifa mensual preparada"],
    }


def load_account_financial_history(client: str) -> dict[str, Any]:
    """Filter annual evidence by exact dates without preparing closes."""
    period = current() or ExecutivePeriod(
        FIRST_DATE, date(2026, 12, 31), "anio"
    )
    reports = []
    for year in range(period.start.year, period.end.year + 1):
        first = max(period.start, date(year, 1, 1))
        last = min(period.end, date(year, 12, 31))
        reports.append(_annual_history(client, year, first, last))
    if len(reports) == 1:
        return reports[0]
    result = {
        **reports[0],
        "year": None,
        "period": {
            "start": period.start.isoformat(),
            "end": period.end.isoformat(),
        },
    }
    result["months"] = [
        month for report in reports for month in report["months"]
    ]
    result["pending"] = sorted(
        {p for report in reports for p in report["pending"]}
    )
    result["excluded_dm_ids"] = sorted(
        {p for report in reports for p in report["excluded_dm_ids"]}
    )
    result["investment_trace"] = [
        row for report in reports for row in report["investment_trace"]
    ]
    projects = {}
    for report in reports:
        for project in report["projects"]:
            projects.setdefault(
                project["id"], {"id": project["id"], "months": []}
            )["months"].extend(project["months"])
    result["projects"] = list(projects.values())
    basis = {
        key: sum(report["sold_basis"][key] for report in reports)
        for key in ("revenue", "profit")
    }
    result["sold_basis"] = basis
    result["sold_margin"] = _sold_margin(basis)
    return result


def _annual_history(
    client: str, year: int, first: date, last: date
) -> dict[str, Any]:
    with applied(ExecutivePeriod(date(year, 1, 1), date(year, 12, 31), "anio")):
        reader = LocalSheets()
        catalog = account_activity_catalog(
            reader, project_catalog(reader, year), client, year=year
        )
        with prepared_cost_scope():
            costs = {
                key: cached_project_cost(item["id"])
                for key, item in catalog.items()
                if any(
                    normalize_name(owner) == normalize_name(client)
                    for owner in item["accounts"]
                )
                and not item["id"].upper().endswith(".DM")
            }
        synced = {
            month.strftime("%Y-%m")
            for month in ClockifyMonthSync.objects.filter(
                month__year=year
            ).values_list("month", flat=True)
        }
        return build_history(
            client,
            reader,
            catalog,
            costs,
            synced,
            source_date(),
            start=first,
            end=last,
        )

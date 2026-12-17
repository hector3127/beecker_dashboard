"""Estimate labor from HR bands with the existing entry allocation."""

from datetime import date
from decimal import Decimal
from typing import Any

from apps.datastore.models import ClockifyTimeEntry
from apps.portal.services.capacity_cutoff import (
    cutoff_for,
    seconds_at_cutoff,
    source_date,
)
from apps.profitability.workforce import START
from apps.profitability.workforce_rates import WorkforceRates
from core.exceptions import DashboardError

REASONS = {
    "employee_link_pending": "Vínculo de la persona con Planilla pendiente",
    "employment_period_pending": "Periodo laboral ausente o ambiguo",
    "band_history_conflict": "Banda vigente e histórico requieren revisión",
    "historical_band_pending": "Falta evidencia de la banda en esa fecha",
    "annual_rate_pending": "Falta tarifa estándar de esa banda y año",
    "local_entry_pending": "Falta el registro original de Clockify",
}


def project_evidence(pid: str, account: str) -> tuple[Any, str]:
    """Select persisted hours without publishing any financial preparation."""
    from apps.portal.services import financial_results
    from apps.portal.services.financial_sources import financial_reader
    from apps.portal.services.revenue_costs import (
        CostContext,
        account_project_cost,
        calculate_project_cost,
        future_project_month,
        project_ids,
    )
    from apps.portal.services.roc_allocation import account_scope

    inputs = financial_results.identity()
    saved = account_project_cost(pid, account)
    if saved and saved.get("entry_metadata_version", 0) >= 2:
        if financial_results.identity() != inputs:
            return None, "Las fuentes cambiaron; vuelve a consultar."
        return saved, ""
    if not financial_results.enabled():
        return None, "Falta preparar el alcance local de los registros."
    if future_project_month(pid):
        return None, "El periodo consultado aún no tiene ejecución real."
    try:
        # Reuse the established project/task/date selection in an unpublished
        # memory-only draft. All loaders read local tables and cannot use HTTP.
        with financial_results.preparation_scope() as state:
            reader = financial_reader()
            ids = project_ids(reader)
            # Monetary inputs intentionally remain empty: this draft selects
            # hours only and must not require legacy bands or CrossMargen.
            context = CostContext(
                reader,
                ids,
                frozenset(value.casefold() for value in ids),
                source_date(),
                rates={},
                bands={},
            )
            calculate_project_cost(pid, context)
            saved = account_scope(
                state.costs.get(pid.casefold()), pid, account, reader
            )
        if financial_results.identity() != inputs:
            return (
                None,
                "Las fuentes cambiaron durante la consulta; "
                "vuelve a consultar.",
            )
        return (
            saved,
            ""
            if saved
            else "Falta evidencia local de los registros del proyecto.",
        )
    except (DashboardError, ValueError) as error:
        return None, str(error)


def estimate_project(
    saved: Any, first: date, last: date, *, resolver=None
) -> dict[str, Any]:
    """Reuse entry identities and scopes, never the other report's money."""
    resolver = resolver or WorkforceRates()
    meta = resolver.metadata()
    if not saved or saved.get("entry_metadata_version", 0) < 2:
        return {
            "available": False,
            "complete": False,
            "preparing": True,
            "source": meta,
            "people": [],
            "cost": None,
        }
    details = saved.get("entry_details", {})
    if saved.get("hours") is None:
        return {
            "available": False,
            "complete": False,
            "source": meta,
            "people": [],
            "cost": None,
        }
    records = ClockifyTimeEntry.objects.in_bulk(details)
    total = Decimal(0)
    hours = Decimal(0)
    missing_hours = Decimal(0)
    people = {}
    trace = []
    priced = 0
    last = min(last, source_date())
    for entry_id, detail in details.items():
        raw = records.get(entry_id)
        day = raw.entry_date if raw else None
        if day and (day < max(first, START) or day > last):
            continue
        quantity = Decimal(str(detail.get("hours") or 0))
        if raw and day:
            allowed = Decimal(
                seconds_at_cutoff(
                    {
                        "duration_seconds": raw.duration_seconds,
                        "start": raw.start,
                    },
                    cutoff_for(day.strftime("%Y-%m")),
                )
            ) / Decimal(3600)
            quantity = min(quantity, allowed)
        quantity = max(quantity, Decimal(0))
        result = (
            resolver.resolve(raw.user_id, day)
            if raw and day
            else {"reason": "local_entry_pending"}
        )
        if result.get("reason") == "before_2026":
            continue
        reason = result.get("reason", "")
        amount = quantity * Decimal(result["rate"]) if not reason else None
        hours += quantity
        if amount is not None:
            total += amount
            priced += 1
        else:
            missing_hours += quantity
        group_key = (
            raw.user_id if raw else detail.get("person"),
            day.strftime("%Y-%m") if day else "",
            result.get("band"),
            result.get("rate_year"),
            result.get("rate"),
            reason,
        )
        person = people.setdefault(
            group_key,
            {
                "name": result.get("name")
                or detail.get("person")
                or "Sin identificar",
                "band": result.get("band"),
                "month": day.strftime("%Y-%m") if day else None,
                "rate_year": result.get("rate_year"),
                "rate": result.get("rate"),
                "rate_revision": result.get("rate_revision"),
                "hours": Decimal(0),
                "cost": Decimal(0) if amount is not None else None,
                "missing": bool(reason),
                "reason": REASONS.get(reason, reason),
                "source_sheet": result.get("source_sheet"),
                "source_row": result.get("source_row"),
            },
        )
        person["hours"] += quantity
        person.setdefault("entry_ids", []).append(entry_id)
        if amount is not None:
            person["cost"] += amount
        trace.append(
            {
                "person": person["name"],
                "task": raw.task_name if raw else detail.get("task"),
                "entry_id": entry_id,
                "date": day.isoformat() if day else None,
                "hours": float(quantity),
                "cost": float(amount) if amount is not None else None,
                "band": result.get("band"),
                "reason": reason,
                "source_sheet": result.get("source_sheet"),
                "source_row": result.get("source_row"),
                "rate_year": result.get("rate_year"),
                "rate_revision": result.get("rate_revision"),
                "rate_source_row": result.get("rate_source_row"),
            }
        )
    allocation_pending = bool(
        saved.get("allocation_pending")
        or saved.get("allocation_pending_entries")
        or saved.get("task_details_complete") is False
        or (not saved.get("complete", False) and not saved.get("missing_hours"))
    )
    # An absent detail must not turn known selected hours into a confirmed zero.
    detail_hours = sum(
        Decimal(str(v.get("hours") or 0)) for v in details.values()
    )
    if abs(detail_hours - Decimal(str(saved.get("hours") or 0))) > Decimal(
        "0.01"
    ):
        allocation_pending = True
    complete = not (
        missing_hours
        or allocation_pending
        or meta.get("error")
        or not meta["available"]
    )
    return {
        "available": True,
        "complete": complete,
        "cost": round(float(total), 2)
        if priced or (not hours and complete)
        else None,
        "hours": float(hours),
        "missing_hours": float(missing_hours),
        "priced_entries": priced,
        "deduplicated_entries": len(trace),
        "allocation_pending": allocation_pending,
        "source": meta,
        "people": [
            {
                **p,
                "hours": float(p["hours"]),
                "cost": round(float(p["cost"]), 2)
                if p["cost"] is not None
                else None,
            }
            for p in people.values()
        ],
        "entries": trace,
    }

"""Project labor costs from native scoped hours and financial monthly rates."""

from datetime import date
from typing import Any

from django.utils import timezone

from apps.clockify import project_rpc
from apps.ejecutivo.services.ixb_rules import belongs_to_nomenclature
from apps.ejecutivo.services.project_hours import hierarchy_nomenclature
from apps.portal.services import operational_results as store
from apps.portal.services.capacity_cutoff import cutoff_for, seconds_at_cutoff
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.project_cost_breakdown import CostBreakdown
from apps.portal.services.revenue_costs import (
    prepare_cost_context,
    resolve_entry_rate,
)


def calculate(project_id: str) -> dict[str, Any]:
    """Use the selected block without filtering former team members."""
    reader = store.reader()
    loader = store.loader(allow_unprepared=True)
    hours = project_rpc.hours_loader(reader, loader=loader)(project_id)
    source = project_rpc.build_sources(reader)
    nomenclature = hierarchy_nomenclature(project_id, source.project_rows)
    entries = [
        entry
        for entry in hours.entries
        if not nomenclature or belongs_to_nomenclature(entry, nomenclature)
    ]
    now = timezone.now()
    cutoff = cutoff_for(timezone.localdate().strftime("%Y-%m"))
    cutoff = min(now, cutoff) if cutoff else now
    day_limit = timezone.localtime(cutoff).date()
    first = min(
        (e.entry_date.date() for e in entries if e.entry_date),
        default=day_limit,
    )
    years = (min(first.year, day_limit.year), day_limit.year)
    state = store.draft()
    context = state.project_rates.get(years) if state else None
    if context is None:
        with applied(ExecutivePeriod(date(years[0], 1, 1), day_limit, "rango")):
            context = prepare_cost_context(reader=reader, ids=[])
        if state:
            state.project_rates[years] = context
    return price_entries(entries, context, cutoff)


def price_entries(
    entries: list[Any], context: Any, cutoff: Any
) -> dict[str, Any]:
    """Value each provider entry once, preserving missing-rate coverage."""
    seen = set()
    amount = hours = missing = 0.0
    priced = count = 0
    sources = set()
    breakdown = CostBreakdown()
    day_limit = timezone.localtime(cutoff).date()
    for entry in entries:
        if entry.entry_id and entry.entry_id in seen:
            continue
        if entry.entry_id:
            seen.add(entry.entry_id)
        day = entry.entry_date.date() if entry.entry_date else None
        if day and day > day_limit:
            continue
        duration = (
            seconds_at_cutoff(
                {
                    "start": entry.started_at.isoformat()
                    if entry.started_at
                    else "",
                    "duration_seconds": round(entry.duration_hours * 3600),
                },
                cutoff,
            )
            / 3600
        )
        if duration <= 0:
            continue
        count += 1
        hours += duration
        if not day or not entry.entry_id:
            missing += duration
            breakdown.add(
                entry,
                day,
                duration,
                missing_reason="Sin fecha" if not day else "Sin ID de registro",
            )
            continue
        band, band_month, rate, source = resolve_entry_rate(
            context, entry.resource_name, day, entry.entry_id
        )
        if rate is None or rate <= 0:
            missing += duration
            breakdown.add(
                entry,
                day,
                duration,
                band=str(band),
                band_month=str(band_month),
                source=source,
                missing_reason="Sin banda o tarifa de costo",
            )
            continue
        priced += 1
        amount += duration * rate
        sources.add(source)
        breakdown.add(
            entry,
            day,
            duration,
            band=str(band),
            band_month=str(band_month),
            rate=rate,
            source=source,
            cost=duration * rate,
        )
    return {
        "ok": True,
        "cost": round(amount, 2) if priced or not count else None,
        "currency": "USD",
        "hours": round(hours, 2),
        "missingHours": round(missing, 2),
        "complete": missing == 0,
        "entryCount": count,
        "rateSources": sorted(sources),
        "cut": cutoff.isoformat(),
        "breakdown": breakdown.result(),
    }

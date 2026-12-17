"""Un mismo corte mensual para capacidad asignada y consumo del equipo ROC."""

import calendar
from datetime import date
from typing import Any

from django.db import transaction
from django.db.models import Count, Q, Sum

from apps.portal.models import (
    RocClockifyEntry,
    RocClockifyImport,
    RocMonthlyCapacity,
)
from apps.portal.services.clockify_capacity import FOOD_PROJECT_ID


def capacity_entries(month=None):
    """Equipo ROC sin Comida ni residentes; conserva los datos originales."""
    from apps.portal.services.roc_population import without_residents

    rows = RocClockifyEntry.objects.exclude(project_id=FOOD_PROJECT_ID)
    if month:
        rows = rows.filter(month=str(month)[:7] + "-01")
        from apps.portal.services.workforce_capacity import enabled

        if enabled(str(month)[:7]):
            from apps.portal.services.roc_workforce import (
                eligible_entries,
                roster,
            )

            return eligible_entries(rows, roster(str(month)[:7]))
    return without_residents(rows)


def observed_month(month: str, run: RocClockifyImport) -> dict[str, Any]:
    """Original observation calculation, also used by the preparation job."""
    from apps.portal.services.roc_consumption import consumption_summary

    rows = capacity_entries(month).filter(import_run=run)
    totals = rows.aggregate(
        seconds=Sum("duration_seconds"),
        billable_seconds=Sum("duration_seconds", filter=Q(billable=True)),
        entries=Count("pk"),
        people=Count("user_id", distinct=True),
    )
    return {
        **totals,
        "seconds": totals["seconds"] or 0,
        "billable_seconds": totals["billable_seconds"] or 0,
        "services": {
            row["service"]: row["seconds"]
            for row in rows.values("service").annotate(
                seconds=Sum("duration_seconds")
            )
        },
        "consumption": consumption_summary(rows),
    }


@transaction.atomic
def monthly_summary(month):
    """Capacidad del mes completo y horas reales hasta el corte disponible."""
    try:
        start = date.fromisoformat(str(month) + "-01")
    except ValueError:
        return None
    plan = RocMonthlyCapacity.objects.filter(month=start).first()
    run = RocClockifyImport.objects.order_by("-imported_at", "-pk").first()
    covered = bool(run and run.start_date <= start <= run.end_date)
    actual = None
    service_hours = {}
    billable = None
    entries = None
    people = None
    consumption = None
    if covered:
        from apps.portal.services.roc_prepared_hours import read_prepared_month

        totals = read_prepared_month(start, run)
        if totals is None:
            totals = observed_month(month, run)
        actual = totals["seconds"] / 3600
        billable = totals["billable_seconds"] / 3600
        entries = totals["entries"]
        people = totals["people"]
        service_hours = {
            key: seconds / 3600 for key, seconds in totals["services"].items()
        }
        consumption = totals["consumption"]
    capacity = float(plan.capacity_hours) if plan else None
    from apps.portal.services.workforce_capacity import enabled

    hr = None
    if enabled(str(month)):
        from apps.portal.services.roc_workforce import roster

        hr = roster(str(month))
        capacity = (
            (len(hr) * plan.working_days * float(plan.hours_per_day))
            if plan
            else None
        )
    return {
        "month": start.strftime("%Y-%m"),
        "capacity": capacity,
        "resources": len(hr)
        if hr is not None
        else plan.resources
        if plan
        else None,
        "working_days": plan.working_days if plan else None,
        "hours_per_day": float(plan.hours_per_day) if plan else None,
        "capacity_adjustment": 0
        if hr is not None and plan
        else float(
            plan.capacity_hours
            - plan.resources * plan.working_days * plan.hours_per_day
        )
        if plan
        else None,
        "source": "Planilla Máster; " + plan.source
        if hr is not None and plan
        else plan.source
        if plan
        else "",
        **({"workforce": hr.metadata} if hr is not None else {}),
        "actual": actual,
        "billable": billable,
        "entries": entries,
        "people_with_hours": people,
        "difference": capacity - actual
        if capacity is not None and actual is not None
        else None,
        "services": service_hours,
        "consumption": consumption,
        "cut": run.end_date.isoformat() if covered else None,
        "partial": bool(
            (hr is not None and hr.metadata["partial"])
            or covered
            and run
            and run.end_date
            < start.replace(day=calendar.monthrange(start.year, start.month)[1])
        ),
    }

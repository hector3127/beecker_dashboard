"""Horas registradas con Billable: lectura, sin recalcular porcentajes."""

from datetime import date

from apps.datastore.models import ClockifyMonthSync, ClockifyTimeEntry
from apps.gse.services.cells import norm
from apps.portal.services.capacity_cutoff import cutoff_for, seconds_at_cutoff
from apps.portal.services.clockify_capacity import FOOD_PROJECT_ID


def records(month, person=None, *, billable_only=True):
    """Registros Billable originales, recortados al instante configurado."""
    first = date.fromisoformat(month + "-01")
    if not ClockifyMonthSync.objects.filter(month=first).exists():
        return None
    cut = cutoff_for(month)
    query = (
        ClockifyTimeEntry.objects.filter(month=first)
        .exclude(project_id=FOOD_PROJECT_ID)
        .order_by("entry_date", "start", "entry_id")
    )
    if billable_only:
        query = query.filter(billable=True)
    if cut:
        query = query.filter(entry_date__lte=cut.date())
    result = []
    for row in query.iterator():
        if person is not None and norm(row.user_name) != norm(person):
            continue
        seconds = seconds_at_cutoff(
            {"start": row.start, "duration_seconds": row.duration_seconds}, cut
        )
        if seconds <= 0:
            continue
        result.append(
            {
                "id": row.entry_id,
                "person": row.user_name,
                "date": row.entry_date.isoformat() if row.entry_date else "",
                "project": row.project_name,
                "project_id": row.project_id,
                "billable": row.billable,
                "task": row.task_name,
                "description": row.description,
                "tags": row.tags,
                "hours": seconds / 3600,
            }
        )
    return result


def monthly_rows(people, months):
    """Misma población visible, con horas registradas de cada mes."""
    totals = []
    for month in months:
        entries = records(month)
        if entries is None:
            totals.append(None)
            continue
        values = {}
        for row in entries:
            key = norm(row["person"])
            values[key] = values.get(key, 0) + row["hours"]
        totals.append(values)
    return [
        {
            "name": person.name,
            "role": person.role,
            "inactive": person.inactive,
            "months": [
                {
                    "month": month,
                    "hours": round(values.get(norm(person.name), 0), 2)
                    if values is not None
                    else None,
                }
                for month, values in zip(months, totals, strict=True)
            ],
        }
        for person in people
    ]

"""Corte explícito de capacidad, sin borrar los registros de las fuentes."""

from calendar import monthrange
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime
from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db.models import QuerySet
from django.utils import timezone
from django.utils.dateparse import parse_datetime

_job_cutoff: ContextVar[str | None] = ContextVar(
    "capacity_job_cutoff", default=None
)


def configured_cutoff() -> str:
    """Use a job-local cut without changing the web process configuration."""
    value = _job_cutoff.get()
    return (
        value
        if value is not None
        else getattr(settings, "OPERATIONS_CAPACITY_CUTOFF", "")
    )


def source_date() -> date:
    """Never require hours after an explicitly requested reporting cut."""
    raw = configured_cutoff()
    today = timezone.localdate()
    if not raw:
        if getattr(settings, "CLOCKIFY_STORE_ENABLED", False):
            from apps.datastore.models import ClockifyMonthSync

            latest = (
                ClockifyMonthSync.objects.filter(month__lte=today)
                .order_by("-month")
                .values_list("month", "synced_at")
                .first()
            )
            if latest:
                month, stamp = latest
                last = month.replace(day=monthrange(month.year, month.month)[1])
                return min(today, last, timezone.localtime(stamp).date())
        return today
    moment = parse_datetime(raw)
    if moment is None or timezone.is_naive(moment):
        raise ImproperlyConfigured(
            "OPERATIONS_CAPACITY_CUTOFF requiere fecha, hora y zona."
        )
    return min(today, timezone.localtime(moment).date())


@contextmanager
def applied_cutoff(value: str) -> Iterator[None]:
    """Prepare a known cut independently, including the explicit empty cut."""
    moment = parse_datetime(value) if value else None
    if value and (moment is None or timezone.is_naive(moment)):
        raise ImproperlyConfigured(
            "OPERATIONS_CAPACITY_CUTOFF requiere fecha, hora y zona."
        )
    token = _job_cutoff.set(value)
    try:
        yield
    finally:
        _job_cutoff.reset(token)


def cutoff_for(month: str) -> datetime | None:
    """Devuelve el instante configurado solo para su mes local."""
    raw = configured_cutoff()
    if not raw:
        return None
    moment = parse_datetime(raw)
    if moment is None or timezone.is_naive(moment):
        raise ImproperlyConfigured(
            "OPERATIONS_CAPACITY_CUTOFF requiere fecha, hora y zona."
        )
    return moment if moment.strftime("%Y-%m") == month else None


def through_cutoff(rows: QuerySet[Any], month: str) -> QuerySet[Any]:
    """Limita fechas del reporte; los datos posteriores siguen guardados."""
    cutoff = cutoff_for(month)
    return rows.filter(entry_date__lte=cutoff.date()) if cutoff else rows


def seconds_at_cutoff(row: Mapping[str, Any], cutoff: datetime | None) -> int:
    """Recorta también un registro que cruza la hora del corte."""
    seconds: int = row["duration_seconds"]
    if cutoff is None:
        return seconds
    start = parse_datetime(row.get("start") or "")
    if start is None:
        return seconds
    if timezone.is_naive(start):
        start = timezone.make_aware(start, cutoff.tzinfo)
    return min(seconds, max(0, int((cutoff - start).total_seconds())))


def read_hours_at_cutoff(
    month: str, user_ids: Iterable[str] | None = None
) -> list[Any]:
    """HourRecord para GSE con el mismo límite temporal que instalada."""
    from apps.datastore.models import ClockifyTimeEntry
    from apps.gse.services.base_store import HourRecord
    from apps.gse.services.cells import norm
    from apps.portal.services.capacity_roster import operations_roster

    people = operations_roster(month)
    starts = {
        norm(p["name"]): p["capacity_start"]
        for p in people
        if p.get("capacity_start")
    }
    rows = through_cutoff(
        ClockifyTimeEntry.objects.filter(month=month + "-01"), month
    )
    if user_ids is not None:
        rows = rows.filter(user_id__in=user_ids)
    cutoff = cutoff_for(month)
    result = []
    from apps.portal.services.capacity_roster import roster_match
    from apps.portal.services.workforce_capacity import contains_day

    for entry in rows.iterator():
        if getattr(people, "metadata", None):
            person = roster_match(people, entry.user_id, entry.user_name)
            if person is not None and not contains_day(
                person, entry.entry_date
            ):
                continue
        joined = starts.get(norm(entry.user_name))
        if joined and entry.entry_date.isoformat() < joined:
            continue
        seconds = seconds_at_cutoff(
            {
                "start": entry.start,
                "duration_seconds": entry.duration_seconds,
            },
            cutoff,
        )
        if seconds <= 0:
            continue
        result.append(
            HourRecord(
                record_id=entry.entry_id,
                user_id=entry.user_id,
                resource=entry.user_name,
                project=entry.project_name,
                task=entry.task_name,
                tags=entry.tags,
                billable=entry.billable,
                day=entry.entry_date.isoformat(),
                hours=seconds / 3600,
            )
        )
    return result


def cut_roster(gse: dict[str, Any], month: str) -> dict[str, Any]:
    """Capacidad hasta el corte, respetando el inicio conocido de cada alta."""
    from datetime import date, timedelta

    from apps.portal.services.holidays import count_business_days

    cutoff = cutoff_for(month)
    if cutoff is None:
        return gse
    days = count_business_days(month, cutoff.date())
    for person in gse.get("plantilla", []):
        available = days * 8
        if person.get("capacidadInicio"):
            joined = date.fromisoformat(person["capacidadInicio"])
            available -= (
                count_business_days(month, joined - timedelta(days=1)) * 8
            )
        person["capacidad_horas"] = min(
            person.get("capacidad_horas", days * 8), max(0, available)
        )
    return gse

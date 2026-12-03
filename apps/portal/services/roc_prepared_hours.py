"""Prepare ROC observations on source updates, without a cache backend."""

import hashlib
from datetime import date, timedelta
from typing import Any

from django.db import transaction

from apps.datastore.models import SheetSnapshot
from apps.datastore.services.evidence_store import canonical_bytes
from apps.portal.models import RocClockifyImport, RocMonthlyHours

DEPENDENCIES = ("Servicios", "CatalagoProyectos", "Bandas/rol")
CALCULATION_VERSION = 1
OBSERVATION_FIELDS = (
    "seconds",
    "billable_seconds",
    "entries",
    "people",
    "services",
    "consumption",
)


def dependency_signature() -> str:
    """Detect source edits, including ORM writes retaining the old timestamp."""
    sources = list(
        SheetSnapshot.objects.filter(name__in=DEPENDENCIES)
        .order_by("name")
        .values_list("name", "rows")
    )
    return hashlib.sha256(canonical_bytes(sources)).hexdigest()


def source_signature(run: RocClockifyImport, dependencies: str) -> str:
    """Bind results to an observation and classification version."""
    return hashlib.sha256(
        canonical_bytes(
            {
                "calculation": CALCULATION_VERSION,
                "import": run.pk,
                "revision": run.hours_revision,
                "start": run.start_date.isoformat(),
                "end": run.end_date.isoformat(),
                "sheets": dependencies,
            }
        )
    ).hexdigest()


def read_prepared_month(
    month: date, run: RocClockifyImport
) -> dict[str, Any] | None:
    """Never serve a result for older hours or classification inputs."""
    signature = source_signature(run, dependency_signature())
    saved = (
        RocMonthlyHours.objects.filter(
            import_run=run, month=month, source_signature=signature
        )
        .values(*OBSERVATION_FIELDS)
        .first()
    )
    return {key: saved[key] for key in OBSERVATION_FIELDS} if saved else None


@transaction.atomic
def prepare_months(month: date | None = None, *, force: bool = False) -> int:
    """Publish complete monthly results with their source revision."""
    from apps.portal.services.roc_monthly_capacity import observed_month

    run = (
        RocClockifyImport.objects.select_for_update()
        .order_by("-imported_at", "-pk")
        .first()
    )
    if run is None:
        return 0
    signature = source_signature(run, dependency_signature())
    current = run.start_date.replace(day=1)
    count = 0
    while current <= run.end_date:
        if current >= run.start_date and (month is None or current == month):
            saved = RocMonthlyHours.objects.filter(
                import_run=run, month=current
            )
            if force or not saved.filter(source_signature=signature).exists():
                values = observed_month(current.strftime("%Y-%m"), run)
                RocMonthlyHours.objects.update_or_create(
                    import_run=run,
                    month=current,
                    defaults={"source_signature": signature, **values},
                )
                count += 1
        current = (current + timedelta(days=32)).replace(day=1)
    if signature != source_signature(
        RocClockifyImport.objects.get(pk=run.pk), dependency_signature()
    ):
        raise ValueError(
            "ROC inputs changed during preparation; retry the job."
        )
    if count:
        from core.data_cache import bump_revision

        bump_revision()
    return count

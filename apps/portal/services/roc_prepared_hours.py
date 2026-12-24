"""Prepare ROC observations on source updates, without a cache backend."""

import hashlib
from datetime import date, timedelta
from typing import Any

from django.db import transaction

from apps.datastore.models import SheetSnapshot
from apps.datastore.services.evidence_store import canonical_bytes
from apps.portal.models import RocClockifyImport, RocMonthlyHours
from core.sheets.project_classification_archive import ARCHIVE_NAME

DEPENDENCIES = ("Servicios", ARCHIVE_NAME, "Bandas/rol")
CALCULATION_VERSION = 1
OBSERVATION_FIELDS = (
    "seconds",
    "billable_seconds",
    "entries",
    "people",
    "services",
    "consumption",
)


def dependency_signature(month: date | None = None) -> str:
    """Detect source edits, including ORM writes retaining the old timestamp."""
    from apps.portal.services.workforce_capacity import enabled

    migrated = month is not None and enabled(month.strftime("%Y-%m"))
    dependencies = tuple(
        n for n in DEPENDENCIES if not migrated or n != "Bandas/rol"
    )
    sources = list(
        SheetSnapshot.objects.filter(name__in=dependencies)
        .order_by("name")
        .values_list("name", "rows")
    )
    # Preserve signatures of already published observations byte-for-byte.
    sources = sorted(
        ("CatalagoProyectos" if name == ARCHIVE_NAME else name, rows)
        for name, rows in sources
    )
    from django.conf import settings

    from apps.portal.services.workforce_capacity import signature

    if settings.PLANILLA_MASTER_SPREADSHEET_ID:
        sources.append(["roc_workforce", signature()])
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
    signature = source_signature(run, dependency_signature(month))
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
    from apps.portal.services.workforce_capacity import enabled

    inputs = {}
    dependencies = {}
    samples = {}
    current = run.start_date.replace(day=1)
    count = 0
    while current <= run.end_date:
        if current >= run.start_date and (month is None or current == month):
            migrated = enabled(current.strftime("%Y-%m"))
            if migrated not in dependencies:
                dependencies[migrated] = dependency_signature(current)
                samples[migrated] = current
            inputs[current] = dependencies[migrated]
            signature = source_signature(run, inputs[current])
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
    latest_run = RocClockifyImport.objects.get(pk=run.pk)
    latest_dependencies = {
        migrated: dependency_signature(sample)
        for migrated, sample in samples.items()
    }
    if any(
        source_signature(run, identity)
        != source_signature(
            latest_run,
            latest_dependencies[enabled(key.strftime("%Y-%m"))],
        )
        for key, identity in inputs.items()
    ):
        raise ValueError(
            "ROC inputs changed during preparation; retry the job."
        )
    if count:
        from core.data_cache import bump_revision

        bump_revision()
    return count

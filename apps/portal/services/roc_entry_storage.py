"""ROC observations reference general hours or an exact independent snapshot."""

import hashlib
from collections import defaultdict
from collections.abc import Collection, Iterable
from itertools import batched
from typing import Any

from django.db import connections, models, transaction
from django.db.models import F
from django.db.models.functions import Coalesce

from apps.datastore.services.evidence_store import (
    canonical_bytes,
    read_document,
    store_document,
)

COMMON = {
    "project_id": "project_id",
    "project": "project_name",
    "description": "description",
    "task": "task_name",
    "user_id": "user_id",
    "user": "user_name",
    "tags": "tags",
    "billable": "billable",
    "entry_date": "entry_date",
    "month": "month",
    "duration_seconds": "duration_seconds",
}


def touch_imports(import_ids: Iterable[int]) -> None:
    """Invalidate prepared observations in the same transaction as edits."""
    from apps.portal.models import RocClockifyImport

    changed = RocClockifyImport.objects.filter(pk__in=set(import_ids)).update(
        hours_revision=F("hours_revision") + 1
    )
    if changed:
        from core.data_cache import bump_revision

        bump_revision()


def general_values(entry: Any) -> dict[str, Any]:
    """Fields actually observed in the ROC report, with their original types."""
    return {key: getattr(entry, value) for key, value in COMMON.items()}


def snapshot_for(entry_id: str, values: dict[str, Any]) -> Any:
    """Keep a dated ROC observation if the general source differs or changes."""
    from apps.portal.models import RocTimeEntrySnapshot

    encoded = {
        key: value.isoformat() if hasattr(value, "isoformat") else value
        for key, value in values.items()
    }
    digest = hashlib.sha256(
        canonical_bytes({"entry_id": entry_id, "fields": encoded})
    ).hexdigest()
    snapshot, _ = RocTimeEntrySnapshot.objects.get_or_create(
        digest=digest, defaults={"entry_id": entry_id, **values}
    )
    return snapshot


def prepare_reference(row: Any, general: Any = None) -> None:
    """Share only exact observations, not just coincident IDs or durations."""
    from apps.datastore.models import ClockifyTimeEntry

    pending = getattr(row, "_observation_values", {})
    values = {key: row.__dict__.get(key, pending.get(key)) for key in COMMON}
    if any(value is None for value in values.values()):
        if row.snapshot_id:
            baseline = {key: getattr(row.snapshot, key) for key in COMMON}
        elif row.source_entry_id:
            baseline = general_values(row.source_entry)
        else:
            raise ValueError("ROC observation needs complete source fields")
        values = {
            key: value if value is not None else baseline[key]
            for key, value in values.items()
        }
    if general is None:
        general = (
            ClockifyTimeEntry.objects.select_for_update()
            .filter(entry_id=row.entry_id)
            .first()
        )
    if general is not None and general_values(general) == values:
        row.source_entry = general
        row.snapshot = None
    else:
        row.snapshot = snapshot_for(row.entry_id, values)
        row.source_entry = None
    row._observation_values = values
    for key, value in values.items():
        setattr(row, key, value)


def save_raw_documents(rows: list[Any]) -> None:
    """One compressed raw report per import; never one JSON copy per row."""
    from apps.portal.models import RocClockifyImport

    groups: dict[int, dict[str, Any]] = defaultdict(dict)
    for row in rows:
        if "_raw_observation" in row.__dict__:
            groups[row.import_run_id][row.entry_id] = row._raw_observation
    for run_id, values in groups.items():
        run = RocClockifyImport.objects.select_for_update().get(pk=run_id)
        raw = read_document(run.raw_document) if run.raw_document_id else {}
        raw.update(values)
        run.raw_document = store_document(raw)
        run.save(update_fields=["raw_document"])


def raw_observation(row: Any) -> Any:
    """Recover the original report row without changing its representation."""
    if "_raw_observation" in row.__dict__:
        return row._raw_observation
    run = row.import_run
    if not run.raw_document_id:
        return {}
    cache = getattr(run, "_raw_report", None)
    if cache is None or cache[0] != run.raw_document_id:
        cache = (run.raw_document_id, read_document(run.raw_document))
        run._raw_report = cache
    return cache[1].get(row.entry_id, {})


def freeze_before_general_replace(entry_ids: Any) -> int:
    """Copy-on-write preserves the ROC cut before general hours are replaced."""
    from apps.portal.models import RocClockifyEntry

    rows = RocClockifyEntry.objects.filter(source_entry_id__in=entry_ids)
    count = 0
    for row in list(rows):
        values = {key: getattr(row, key) for key in COMMON}
        snapshot = snapshot_for(row.entry_id, values)
        models.QuerySet.update(
            RocClockifyEntry.objects.filter(pk=row.pk),
            source_entry=None,
            snapshot=snapshot,
        )
        count += 1
    return count


def relink_equal_observations(entry_ids: Any) -> int:
    """After replacement, identical hours share storage again."""
    from apps.datastore.models import ClockifyTimeEntry
    from apps.portal.models import RocClockifyEntry, RocTimeEntrySnapshot

    rows = list(
        RocClockifyEntry.objects.filter(
            entry_id__in=entry_ids, source_entry__isnull=True
        )
    )
    general = ClockifyTimeEntry.objects.in_bulk([r.entry_id for r in rows])
    old = []
    for row in rows:
        source = general.get(row.entry_id)
        if source is not None and general_values(source) == {
            key: getattr(row, key) for key in COMMON
        }:
            old.append(row.snapshot_id)
            models.QuerySet.update(
                RocClockifyEntry.objects.filter(pk=row.pk),
                source_entry=source,
                snapshot=None,
            )
    if old:
        RocTimeEntrySnapshot.objects.filter(
            pk__in=old, observations__isnull=True
        ).delete()
    return len(old)


class RocEntryQuerySet(models.QuerySet[Any]):
    """Query shared hours with the report's existing filters and aggregates."""

    def bulk_create(
        self,
        objs: Iterable[Any],
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Collection[str] | None = None,
        unique_fields: Collection[str] | None = None,
    ) -> list[Any]:
        """Publish observations and evidence in one transaction."""
        from apps.datastore.models import ClockifyTimeEntry

        rows = list(objs)
        with transaction.atomic():
            import_ids = {r.import_run_id for r in rows}
            lookup_size = min(
                connections[self.db].features.max_query_params or 1000, 1000
            )
            for ids in batched((r.entry_id for r in rows), lookup_size):
                import_ids.update(
                    self.model._base_manager.using(self.db)
                    .filter(entry_id__in=ids)
                    .values_list("import_run_id", flat=True)
                )
            general = ClockifyTimeEntry.objects.select_for_update().in_bulk(
                [r.entry_id for r in rows]
            )
            for row in rows:
                prepare_reference(row, general.get(row.entry_id))
            save_raw_documents(rows)
            result = super().bulk_create(
                rows,
                batch_size=batch_size,
                ignore_conflicts=ignore_conflicts,
                update_conflicts=update_conflicts,
                update_fields=update_fields,
                unique_fields=unique_fields,
            )
            touch_imports(import_ids)
            return result

    def delete(self) -> tuple[int, dict[str, int]]:
        """Removing observations invalidates their prepared monthly totals."""
        with transaction.atomic():
            import_ids = set(self.values_list("import_run_id", flat=True))
            result = super().delete()
            touch_imports(import_ids)
            return result

    def update(self, **kwargs: Any) -> int:
        """Edit a ROC observation independently of general hours."""
        common = {key: value for key, value in kwargs.items() if key in COMMON}
        if not common:
            moved = kwargs.get("import_run_id", kwargs.get("import_run"))
            if hasattr(moved, "resolve_expression"):
                raise ValueError("ROC import changes require literal values")
            with transaction.atomic():
                import_ids = set(self.values_list("import_run_id", flat=True))
                if moved is not None:
                    import_ids.add(getattr(moved, "pk", moved))
                count = super().update(**kwargs)
                touch_imports(import_ids)
                return count
        if any(
            hasattr(value, "resolve_expression") for value in common.values()
        ):
            raise ValueError("ROC observation edits require literal values")
        count = 0
        with transaction.atomic():
            for row in self:
                for key, value in kwargs.items():
                    setattr(row, key, value)
                row.save()
                count += 1
        return count


class RocEntryManager(models.Manager[Any]):
    """Expose one SQL projection over shared hours and exceptional snapshots."""

    def get_queryset(self) -> Any:
        """SQL aliases preserve the report's names and aggregate semantics."""
        return RocEntryQuerySet(
            self.model, using=self._db, hints=getattr(self, "_hints", None)
        ).annotate(
            **{
                key: Coalesce(
                    F("snapshot__" + key), F("source_entry__" + source)
                )
                for key, source in COMMON.items()
            }
        )

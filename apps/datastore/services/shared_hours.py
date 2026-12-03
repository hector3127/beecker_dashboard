"""Protect a shared ROC cut from unversioned edits to general hours."""

from typing import Any

from django.db import models, transaction

OBSERVED_FIELDS = frozenset(
    {
        "project_id",
        "project_name",
        "description",
        "task_name",
        "user_id",
        "user_name",
        "tags",
        "billable",
        "entry_date",
        "month",
        "duration_seconds",
    }
)


def reject_unversioned_edit(queryset: models.QuerySet[Any]) -> None:
    """Monthly synchronization freezes ROC before replacing these records."""
    from apps.portal.models import RocClockifyEntry

    if RocClockifyEntry._base_manager.filter(
        source_entry_id__in=queryset.values("pk")
    ).exists():
        raise ValueError(
            "Shared ROC hours require versioned replacement via save_month."
        )


class SharedHoursQuerySet(models.QuerySet[Any]):
    """Unversioned bulk edits cannot change an already published ROC cut."""

    def update(self, **kwargs: Any) -> int:
        """Require the versioned writer for shared observations."""
        with transaction.atomic():
            if OBSERVED_FIELDS.intersection(kwargs):
                list(self.select_for_update().values_list("pk", flat=True))
                reject_unversioned_edit(self)
            return super().update(**kwargs)


class SharedHoursManager(models.Manager[Any]):
    """The public sync writer remains the only mutator of shared values."""

    def get_queryset(self) -> SharedHoursQuerySet:
        """Use the guarded queryset for ordinary manager write methods."""
        return SharedHoursQuerySet(
            self.model, using=self._db, hints=getattr(self, "_hints", None)
        )

"""Persist only the selected Daily project, never credentials or replies."""

from typing import Any

from django.db import transaction

from apps.daily.services.azure_connection import ACTIVE_PROJECT_KEY
from apps.datastore.models import SheetSnapshot
from apps.portal.services.aer_source_actions import mirror

NAME = "__azure_active_project__"


class ProjectState:
    """ConnectionStore adapter with the same absent/default semantics."""

    def get(self, key: str) -> Any:
        """Missing selection falls back to the configured project."""
        if key != ACTIVE_PROJECT_KEY:
            raise ValueError("Only the active Azure project may be stored")
        rows = (
            SheetSnapshot.objects.filter(name=NAME)
            .values_list("rows", flat=True)
            .first()
        )
        return rows.get("project") if isinstance(rows, dict) else None

    @transaction.atomic
    def set(self, key: str, value: object, timeout: Any = None) -> None:
        """A selection persists across restarts without changing hour cuts."""
        if key != ACTIVE_PROJECT_KEY or not isinstance(value, str):
            raise ValueError("Only an Azure project name may be stored")
        mirror(NAME, {"project": value})

    def delete(self, key: str) -> None:
        """Reset to configuration, with no credentials in the database."""
        if key != ACTIVE_PROJECT_KEY:
            raise ValueError("Only the active Azure project may be stored")
        mirror(NAME, {})

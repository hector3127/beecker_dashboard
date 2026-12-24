"""Read-only local financial sources; preparation cannot download data."""

from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from django.conf import settings

from apps.clockify.exceptions import ClockifyProjectError
from apps.clockify.services.time_entry_loader import ClockifyTimeEntryLoader
from apps.datastore.models import SheetSnapshot
from apps.datastore.services.clockify_catalog import read_projects, read_tasks
from apps.portal.services import financial_results
from core.exceptions import DashboardError, SheetNotFoundError
from core.sheets.repository import build_row_object
from core.utils.text import to_text


class LocalSheets:
    """One immutable set of synchronized sheet inputs per calculation."""

    def __init__(self) -> None:
        self.rows = dict(SheetSnapshot.objects.values_list("name", "rows"))
        from core.sheets.project_classification_archive import (
            ARCHIVE_NAME,
            RETIRED_NAMES,
        )

        archive = self.rows.get(ARCHIVE_NAME)
        for retired in RETIRED_NAMES:
            self.rows.pop(retired, None)
        if isinstance(archive, list):
            self.rows["CatalogoProyectos"] = archive
        from apps.datastore.models import ClientAlias
        from core.utils.text import normalize_name

        aliases = {
            row.key: row.client.name
            for row in ClientAlias.objects.filter(manual=True).select_related(
                "client"
            )
        }
        for name, rows in self.rows.items():
            if not rows or name not in {
                "DataRevenue",
                "MPB",
                "ROC",
                "Proyectos",
                "Historico_Proyectos",
            }:
                continue
            columns = {1} if name == "DataRevenue" else set()
            if name != "DataRevenue":
                for row in rows[:12]:
                    columns.update(
                        i
                        for i, value in enumerate(row)
                        if normalize_name(value)
                        in {"cuenta", "cliente", "account", "account name"}
                    )
            for row in rows[1:]:
                for column in columns:
                    if (
                        column < len(row)
                        and normalize_name(row[column]) in aliases
                    ):
                        row[column] = aliases[normalize_name(row[column])]
        from apps.portal.services.capture_storage import overlay

        overlay(self.rows)

    def sheet_exists(self, sheet_name: str) -> bool:
        """Only synchronized sheets are eligible sources."""
        return sheet_name in self.rows

    def prefetch(self, sheet_names: Iterable[str]) -> None:
        """The source set was read together at construction."""

    def list_sheet_names(self) -> list[str]:
        """Expose only names already present in the local database."""
        available = [
            name for name, rows in self.rows.items() if isinstance(rows, list)
        ]
        recorded = self.rows.get("__sheet_ids__", {})
        ordered = (
            [name for name in recorded if name in available]
            if isinstance(recorded, dict)
            else []
        )
        return ordered + [name for name in available if name not in ordered]

    def read_values(self, sheet_name: str) -> Any:
        """A missing source stays an explicit preparation error."""
        if self.rows.get("__ai_sources_pending__", {}).get(sheet_name):
            raise DashboardError(
                f"La hoja {sheet_name} tiene cambios pendientes de sincronizar."
            )
        if self.rows.get("__azure_manual_pending__", {}).get(sheet_name):
            raise DashboardError(
                f"La hoja {sheet_name} tiene cambios pendientes de sincronizar."
            )
        if self.rows.get("__ixs_manual_pending__", {}).get(sheet_name):
            raise DashboardError(
                f"La hoja {sheet_name} tiene cambios pendientes de sincronizar."
            )
        if sheet_name not in self.rows:
            raise SheetNotFoundError(f"Falta sincronizar la hoja {sheet_name}.")
        return self.rows[sheet_name]

    def read_as_objects(self, sheet_name: str) -> Any:
        """Map source headers without altering their values."""
        rows = self.read_values(sheet_name)
        if len(rows) < 2:
            return []
        headers = [to_text(value) for value in rows[0]]
        return [
            build_row_object(headers, row)
            for row in rows[1:]
            if any(value != "" and value is not None for value in row)
        ]

    def read_previews(
        self, sheet_names: Sequence[str], row_count: int, column_count: int
    ) -> Any:
        """Preserve the shared reader protocol without requesting Sheets."""
        return {
            name: [
                row[:column_count] for row in self.read_values(name)[:row_count]
            ]
            for name in sheet_names
        }


class JobReports:
    """Transient report reuse within one job, never a shared cache backend."""

    def __init__(self) -> None:
        self.values: dict[str, object] = {}

    def get(self, key: str) -> object:
        """Reuse a report only inside this calculation."""
        return self.values.get(key)

    def set(self, key: str, value: object, timeout: int) -> None:
        """Discard all intermediates when the job ends."""
        self.values[key] = value


def unavailable_client() -> Any:
    """Never substitute an external fetch for an incomplete local source."""
    raise ClockifyProjectError(
        "Falta sincronizar la cobertura local de Clockify."
    )


class LocalFinancialLoader(ClockifyTimeEntryLoader):
    """Keep original date/task matching while restricting data to the DB."""

    def _load_clockify_projects(self, force_refresh: bool = False) -> Any:
        """Retain provider identities and report-based catalog recovery."""
        if self._projects is None:
            self._projects = read_projects(self.workspace_id)
            if self._projects is None:
                raise ClockifyProjectError(
                    "Falta sincronizar el catálogo Clockify."
                )
        return self._projects

    def load_project_tasks(self, clockify_project_id: str) -> Any:
        """Missing task metadata remains pending instead of making API calls."""
        tasks = read_tasks(self.workspace_id, clockify_project_id)
        if tasks is None:
            raise ClockifyProjectError("Falta sincronizar las tareas Clockify.")
        return tasks


_reading: ContextVar[dict[str, Any] | None] = ContextVar(
    "financial_reading", default=None
)


@contextmanager
def local_read_scope() -> Iterator[None]:
    """Reuse one local source set only within a financial read operation."""
    token = _reading.set({})
    try:
        yield
    finally:
        _reading.reset(token)


def financial_reader() -> Any:
    """Select the local reader only for the persistent financial mode."""
    if not financial_results.enabled():
        from core.sheets.factory import build_sheet_repository

        return build_sheet_repository()
    state = financial_results.draft()
    if state is not None:
        if state.reader is None:
            state.reader = LocalSheets()
        return state.reader
    reading = _reading.get()
    if reading is not None:
        if "reader" not in reading:
            reading["reader"] = LocalSheets()
        return reading["reader"]
    return LocalSheets()


def financial_loader(reader: Any) -> Any:
    """One local loader per job preserves all existing scope calculations."""
    state = financial_results.draft()
    if state is None:
        raise ValueError("Los costos se preparan mediante el job financiero.")
    if state.loader is None:
        from apps.portal.services.capacity_cutoff import source_date

        state.loader = LocalFinancialLoader(
            reader=reader,
            client_factory=unavailable_client,
            workspace_id=settings.CLOCKIFY_WORKSPACE_ID,
            today=source_date(),
            cache_store=JobReports(),
            cache_prefix="financial-job",
        )
    return state.loader

"""Native service interface backed by individual database records."""

from collections.abc import Callable
from copy import deepcopy
from typing import Any

from django.db import OperationalError, transaction

from apps.portal.models import CaptureCollection
from apps.portal.services import capture_storage as storage
from apps.portal.services.capture_schema import COLLECTIONS
from apps.portal.services.capture_values import native_value
from core.exceptions import DashboardError
from core.sheets.project_classification_archive import (
    ARCHIVE_NAME,
    retired_catalog,
)
from core.sheets.repository import build_row_object
from core.sheets.store_read_cache import read_snapshot


class CaptureRepository:
    """Keep native business builders while DB owns migrated reads and writes."""

    def __init__(self, fallback: Any = None) -> None:
        self.fallback = fallback
        self._external: Any = None
        with transaction.atomic():
            self.rows = storage.load_all()
            self.classification = read_snapshot(ARCHIVE_NAME)
            self.versions = dict(
                CaptureCollection.objects.values_list("name", "revision")
            )

    def external(self) -> Any:
        """Construct an external reader only for unmigrated dependencies."""
        if self._external is None:
            self._external = (
                self.fallback() if callable(self.fallback) else self.fallback
            )
        if self._external is None:
            raise DashboardError(
                "Esta operación no corresponde a las capturas locales."
            )
        return self._external

    def __getattr__(self, name: str) -> Any:
        return getattr(self.external(), name)

    def sheet_exists(self, name: str) -> bool:
        """Migrated absence comes only from the collection metadata."""
        if retired_catalog(name) or name == ARCHIVE_NAME:
            return isinstance(self.classification, list)
        return (
            name in self.rows
            if name in COLLECTIONS
            else self.external().sheet_exists(name)
        )

    def read_values(self, name: str) -> Any:
        """Return an independent view of records in their native order."""
        if retired_catalog(name) or name == ARCHIVE_NAME:
            return deepcopy(self.classification or [])
        if name in COLLECTIONS:
            return deepcopy(self.rows.get(name, []))
        return self.external().read_values(name)

    def read_as_objects(self, name: str) -> Any:
        """Retain the header mapping expected by existing builders."""
        if (
            name not in COLLECTIONS
            and not retired_catalog(name)
            and name != ARCHIVE_NAME
        ):
            return self.external().read_as_objects(name)
        rows = self.read_values(name)
        return (
            [build_row_object([str(v) for v in rows[0]], r) for r in rows[1:]]
            if rows
            else []
        )

    def prefetch(self, names: Any) -> None:
        """Only external dependencies may reach the fallback reader."""
        external = [
            name
            for name in names
            if name not in COLLECTIONS
            and not retired_catalog(name)
            and name != ARCHIVE_NAME
        ]
        if external:
            self.external().prefetch(external)

    def list_sheet_names(self) -> list[str]:
        """Merge external sources and database collections uniquely."""
        names = (
            self.external().list_sheet_names()
            if self.fallback is not None
            else []
        )
        return list(
            dict.fromkeys(
                [
                    *(
                        n
                        for n in names
                        if n not in COLLECTIONS and not retired_catalog(n)
                    ),
                    *self.rows,
                    *(
                        ["CatalogoProyectos"]
                        if isinstance(self.classification, list)
                        else []
                    ),
                ]
            )
        )

    def sheet_ids(self) -> dict[str, Any]:
        """Expose a compatibility catalog without external capture IDs."""
        external = (
            self.external().sheet_ids() if self.fallback is not None else {}
        )
        return {
            **{
                k: v
                for k, v in external.items()
                if k not in COLLECTIONS and not retired_catalog(k)
            },
            **dict.fromkeys(self.rows, "database"),
            **(
                {"CatalogoProyectos": -1}
                if isinstance(self.classification, list)
                else {}
            ),
        }

    def read_previews(
        self, names: Any, row_count: int, column_count: int
    ) -> Any:
        """Preview the same local records that full readers see."""
        return {
            name: [r[:column_count] for r in self.read_values(name)[:row_count]]
            for name in names
        }

    def _write(
        self,
        name: str,
        operation: str,
        change: Callable[[list[list[Any]]], Any],
    ) -> Any:
        if name not in COLLECTIONS:
            raise DashboardError(
                "La escritura no pertenece a las capturas migradas."
            )
        try:
            result, version, rows = storage.mutate(
                name, self.versions[name], operation, change
            )
        except OperationalError as error:
            raise DashboardError(
                "No se pudo guardar la captura; "
                "vuelve a cargar e intenta de nuevo."
            ) from error
        self.versions[name] = version
        self.rows[name] = rows
        return result

    def ensure_sheet(self, name: str, headers: Any) -> bool:
        """Initialize a local schema without creating a Google tab."""
        if name not in COLLECTIONS:
            return bool(self.external().ensure_sheet(name, headers))
        current = self.rows.get(name, [])
        if current and current[0] and current[0][0] not in ("", None):
            return False

        def ensure(rows: list[list[Any]]) -> bool:
            if rows:
                rows[0] = list(headers)
            else:
                rows.append(list(headers))
            return True

        return bool(self._write(name, "create", ensure))

    def append_row(self, name: str, values: Any) -> None:
        """Append one record, preserving all native fields."""
        if name not in COLLECTIONS:
            self.external().append_row(name, values)
            return
        if not self.rows.get(name):
            raise DashboardError(
                "Inicializa los campos antes de agregar registros."
            )
        cells = [native_value(value) for value in values]
        self._write(name, "append", lambda rows: rows.append(cells))

    def write_row(self, name: str, number: int, values: Any) -> None:
        """Update a compatibility row under revision checking."""
        if name not in COLLECTIONS:
            self.external().write_row(name, number, values)
            return
        if number < 1:
            raise DashboardError("Fila inválida.")

        def write(rows: list[list[Any]]) -> None:
            while len(rows) < number:
                rows.append([])
            rows[number - 1] = [native_value(v) for v in values]

        self._write(name, "update", write)

    def write_cell(self, name: str, row: int, column: int, value: Any) -> None:
        """Retain native single-field edits and schema extensions."""
        if name not in COLLECTIONS:
            self.external().write_cell(name, row, column, value)
            return
        if row < 1 or column < 1:
            raise DashboardError("Celda inválida.")

        def write(rows: list[list[Any]]) -> None:
            while len(rows) < row:
                rows.append([])
            while len(rows[row - 1]) < column:
                rows[row - 1].append("")
            rows[row - 1][column - 1] = native_value(value)

        self._write(name, "update", write)

    def delete_row(self, name: str, number: int) -> None:
        """Audit removal and keep surviving record identities."""
        if name not in COLLECTIONS:
            self.external().delete_row(name, number)
            return
        if number < 2:
            raise DashboardError("No se permite borrar el esquema de capturas.")

        def delete(rows: list[list[Any]]) -> None:
            if number <= len(rows):
                del rows[number - 1]

        self._write(name, "delete", delete)

    def upsert_row(self, name: str, id_column: str, data: Any) -> None:
        """Use the native ID column, never a guessed name match."""
        if name not in COLLECTIONS:
            self.external().upsert_row(name, id_column, data)
            return
        rows = self.read_values(name)
        headers = rows[0] if rows else []
        if id_column not in headers:
            raise DashboardError("Falta la columna de identificación.")
        index = headers.index(id_column)
        target = next(
            (
                n
                for n, r in enumerate(rows[1:], 2)
                if len(r) > index and r[index] == data[id_column]
            ),
            None,
        )
        values = [data.get(h, "") for h in headers]
        if target is None:
            self.append_row(name, values)
        else:
            self.write_row(name, target, values)

    def replace_rows(
        self, name: str, first_row: int, rows: Any, text_columns: Any = ()
    ) -> None:
        """Replace a range as a single audited transaction."""
        if name not in COLLECTIONS:
            self.external().replace_rows(name, first_row, rows, text_columns)
            return
        if first_row < 2:
            raise DashboardError("No se permite reemplazar el esquema.")

        def replace(values: list[list[Any]]) -> None:
            values[first_row - 1 :] = [list(row) for row in rows]

        self._write(name, "replace", replace)

    def delete_row_range(
        self, name: str, first_row: int, row_count: int
    ) -> None:
        """Delete a batch atomically without losing audit history."""
        if name not in COLLECTIONS:
            self.external().delete_row_range(name, first_row, row_count)
            return
        if first_row < 2 or row_count < 0:
            raise DashboardError("Rango inválido.")

        def delete(rows: list[list[Any]]) -> None:
            del rows[first_row - 1 : first_row - 1 + row_count]

        self._write(name, "delete", delete)

    def write_text_cells(self, name: str, cells: Any) -> None:
        """Apply native text updates without calling a Sheets batch API."""
        if name not in COLLECTIONS:
            self.external().write_text_cells(name, cells)
            return
        for row, column, value in cells:
            self.write_cell(name, row, column, value)

    def insert_column_after(self, name: str, column: int) -> None:
        """Preserve schema alignment for native column maintenance."""
        if name not in COLLECTIONS:
            self.external().insert_column_after(name, column)
            return

        def insert(rows: list[list[Any]]) -> None:
            for row in rows:
                row.insert(column, "")

        self._write(name, "schema", insert)

    def delete_sheet(self, name: str) -> None:
        """Never delete an owned collection or its audit."""
        if name in COLLECTIONS:
            raise DashboardError("No se permite borrar una colección migrada.")
        self.external().delete_sheet(name)


def execute(action: Callable[[], Any]) -> Any:
    """One native multi-record mutation commits or rolls back as a unit."""
    from apps.portal.services.account_source_actions import write_lock

    with write_lock(20), transaction.atomic():
        result = action()
        if isinstance(result, dict) and result.get("ok") is False:
            transaction.set_rollback(True)
        return result

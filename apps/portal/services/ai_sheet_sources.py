"""Local AI history reads and confirmed native Google Sheets writes."""

from collections.abc import Sequence
from typing import Any

from django.db import transaction

from apps.portal.services.account_source_actions import write_lock
from apps.portal.services.aer_source_actions import mirror
from apps.portal.services.financial_sources import LocalSheets
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.sheets.store_read_cache import SHEET_IDS_NAME

SHEETS = (
    "IXS_IA_Analisis",
    "IXS_IA_Memoria",
    "IXS_IA_Minutas",
    "IXS_IA_Carpetas",
    "AER_IA_Analisis",
    "AER_IA_Resumenes",
    "AER_IA_Minutas",
    "AER_IA_Minutas_Config",
    "AER_Acciones_BeeckerCliente",
)
PENDING = "__ai_sources_pending__"


@transaction.atomic
def pending(name: str, clear: bool = False) -> None:
    """Keep uncertain outcomes visible until a confirmed source read."""
    from apps.datastore.models import SheetSnapshot

    row = SheetSnapshot.objects.select_for_update().filter(name=PENDING).first()
    values = dict(row.rows) if row else {}
    if clear:
        values.pop(name, None)
    else:
        values[name] = True
    mirror(PENDING, values)


class AiSheets(LocalSheets):
    """Use the synchronized source and mirror real writes without file cache."""

    def sheet_exists(self, sheet_name: str) -> bool:
        """A known unimported sheet is an error, not an empty history."""
        if sheet_name in SHEETS:
            self._check(sheet_name)
        return super().sheet_exists(sheet_name)

    def _check(self, name: str) -> None:
        if self.rows.get(PENDING, {}).get(name):
            raise DashboardError(
                f"La hoja {name} tiene cambios pendientes de sincronizar."
            )
        if name in self.rows.get(SHEET_IDS_NAME, {}) and name not in self.rows:
            raise DashboardError(f"Falta sincronizar la hoja {name}.")

    def read_values(self, sheet_name: str) -> Any:
        """Never return the old local copy after an uncertain write."""
        if sheet_name in SHEETS:
            self._check(sheet_name)
        return super().read_values(sheet_name)

    def ensure_sheet(self, name: str, headers: Sequence[Any]) -> bool:
        """Preserve actual header maintenance when the native read needs it."""
        self._check(name)
        rows = self.rows.get(name, [])
        if rows and rows[0] and rows[0][0] not in ("", None):
            return False
        return bool(self._write("ensure_sheet", name, headers))

    def append_row(self, name: str, values: Any) -> None:
        """Append once and verify the actual source after mutation."""
        self._write("append_row", name, values)

    def write_row(self, name: str, number: int, values: Any) -> None:
        """Update the native row unchanged."""
        self._write("write_row", name, number, values)

    def write_cell(self, name: str, row: int, column: int, value: Any) -> None:
        """Preserve native header repair and cell edits."""
        self._write("write_cell", name, row, column, value)

    def delete_row(self, name: str, row: int) -> None:
        """Keep existing AI-linked action deletion and source confirmation."""
        self._write("delete_row", name, row)

    def _write(self, method: str, name: str, *args: Any) -> Any:
        if name not in SHEETS:
            raise DashboardError(
                "La escritura no corresponde a una hoja de IA."
            )
        with write_lock(20):
            self._check(name)
            live = build_sheet_repository(use_store=False)
            pending(name)
            self.rows.setdefault(PENDING, {})[name] = True
            try:
                result = getattr(live, method)(name, *args)
            finally:
                try:
                    values = live.read_values(name)
                    catalog = live.sheet_ids()
                    with transaction.atomic():
                        mirror(name, values)
                        mirror(SHEET_IDS_NAME, catalog)
                        pending(name, clear=True)
                    self.rows[name] = values
                    self.rows[SHEET_IDS_NAME] = catalog
                    self.rows[PENDING].pop(name, None)
                except Exception as error:
                    raise DashboardError(
                        "La operación de IA requiere confirmar la copia de "
                        "Sheets. No repitas el alta; sincroniza primero."
                    ) from error
            return result


def build_ai_repository() -> Any:
    """Native disabled-store mode remains available."""
    from apps.portal.services import capture_storage
    from apps.portal.services.operational_results import enabled

    if capture_storage.enabled():
        from apps.portal.services.capture_repository import CaptureRepository

        return CaptureRepository(LocalSheets())

    return AiSheets() if enabled() else build_sheet_repository()

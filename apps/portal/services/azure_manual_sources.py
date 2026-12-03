"""Confirm native Daily progress and pending-sheet operations locally."""

from collections.abc import Callable, Iterable
from typing import Any

from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.daily.constants import (
    DAILY_PENDING_HEADERS,
    SHEET_DAILY_PENDING,
    SHEET_WORK_ITEM_PROGRESS,
    WORK_ITEM_PROGRESS_HEADERS,
)
from apps.daily.services.daily_sheets import DailySheets
from apps.datastore.models import SheetSnapshot
from apps.portal.services.account_source_actions import write_lock
from apps.portal.services.aer_source_actions import mirror
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.sheets.store_read_cache import SHEET_IDS_NAME

PENDING = "__azure_manual_pending__"
SHEETS = {
    SHEET_DAILY_PENDING: DAILY_PENDING_HEADERS,
    SHEET_WORK_ITEM_PROGRESS: WORK_ITEM_PROGRESS_HEADERS,
}
METHODS = {
    "ensure_sheet",
    "append_row",
    "write_row",
    "write_cell",
    "delete_row",
}


@transaction.atomic
def pending(names: Iterable[str], *, clear: bool = False) -> None:
    """Keep an uncertain remote result explicit until source sync succeeds."""
    row = SheetSnapshot.objects.select_for_update().filter(name=PENDING).first()
    values = dict(row.rows) if row else {}
    for name in names:
        if clear:
            values.pop(name, None)
        else:
            values[name] = True
    if values or row:
        mirror(PENDING, values)


class Writer:
    """Track real native writes before forwarding them, without retries."""

    def __init__(self, live: Any) -> None:
        self.live = live
        self.changed: set[str] = set()

    def __getattr__(self, name: str) -> Any:
        target = getattr(self.live, name)
        if name not in METHODS:
            return target

        def write(sheet: str, *args: Any, **kwargs: Any) -> Any:
            if sheet not in SHEETS:
                raise ValueError("Unexpected Azure manual input")
            if sheet not in self.changed:
                pending([sheet])
                self.changed.add(sheet)
            return target(sheet, *args, **kwargs)

        return write


def execute(action: Callable[[DailySheets], dict[str, Any]]) -> dict[str, Any]:
    """Read back the actual source even when the native action fails."""
    with write_lock(20):
        live = build_sheet_repository(use_store=False)
        writer = Writer(live)
        now = timezone.now()
        failures = []
        try:
            result = action(
                DailySheets(writer, writer, now, int(now.timestamp() * 1000))
            )
        finally:
            for name in sorted(writer.changed):
                try:
                    with transaction.atomic():
                        mirror(name, live.read_values(name))
                        pending([name], clear=True)
                except (DashboardError, DatabaseError):
                    failures.append(name)
            if writer.changed:
                try:
                    mirror(SHEET_IDS_NAME, live.sheet_ids())
                except (DashboardError, DatabaseError):
                    failures.append("catálogo de hojas")
        if failures:
            return {
                **result,
                "ok": False,
                "error": "La operación llegó a Sheets, pero falta sincronizar "
                "la copia local: "
                + ", ".join(failures)
                + ". No repitas el alta; sincroniza primero.",
            }
        return result

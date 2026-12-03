"""Real AER writes with read-back, shared locking and explicit sync failures."""

from collections.abc import Callable, Iterable
from typing import Any

from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.aer.constants import MANUAL_SHEETS
from apps.aer.services.manual_store import AerStore
from apps.datastore.models import SheetSnapshot
from apps.portal.services.account_source_actions import write_lock
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.sheets.store_read_cache import SHEET_IDS_NAME, validate_snapshot

PENDING = "__aer_manual_pending__"
WRITE_METHODS = {
    "ensure_sheet",
    "append_row",
    "write_row",
    "write_cell",
    "delete_row",
}


@transaction.atomic
def mirror(name: str, rows: Any) -> None:
    """Manual-source revision is in AER-dependent identities, not all hours."""
    validate_snapshot(name, rows)
    old = SheetSnapshot.objects.filter(name=name).first()
    if old is not None and old.rows == rows:
        return
    SheetSnapshot.objects.update_or_create(
        name=name,
        defaults={
            "rows": rows,
            "row_count": len(rows) if isinstance(rows, list) else 0,
            "synced_at": timezone.now(),
        },
    )


@transaction.atomic
def pending(names: Iterable[str], *, clear: bool = False) -> None:
    """A crash after a remote write must not expose the old local copy."""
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
    """Forward writes unchanged; mark uncertain sources before any mutation."""

    def __init__(self, live: Any) -> None:
        self.live = live
        self.changed: set[str] = set()

    def __getattr__(self, name: str) -> Any:
        target = getattr(self.live, name)
        if name not in WRITE_METHODS:
            return target

        def write(sheet: str, *args: Any, **kwargs: Any) -> Any:
            if sheet not in MANUAL_SHEETS:
                raise ValueError("Unexpected AER manual sheet")
            if sheet not in self.changed:
                pending([sheet])
                self.changed.add(sheet)
            return target(sheet, *args, **kwargs)

        return write


def execute(
    action: Callable[..., dict[str, Any]], args: tuple[Any, ...]
) -> dict[str, Any]:
    """No retries or pretend transaction across Google and the local DB."""
    from apps.portal.services import capture_storage

    if capture_storage.enabled():
        from apps.portal.services.capture_repository import CaptureRepository
        from apps.portal.services.capture_repository import execute as atomic
        from apps.portal.services.financial_sources import LocalSheets

        def invoke():
            repository = CaptureRepository(LocalSheets())
            return action(
                AerStore(repository, repository, timezone.now()), args
            )

        return atomic(invoke)
    with write_lock(5):
        live = build_sheet_repository(use_store=False)
        writer = Writer(live)
        failures = []
        try:
            result = action(
                AerStore(reader=writer, writer=writer, now=timezone.now()), args
            )
        finally:
            for name in sorted(writer.changed):
                try:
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
                "error": "La operación llegó a Sheets, pero falta "
                "sincronizar la copia local: "
                + ", ".join(failures)
                + ". No repitas el alta; sincroniza primero.",
            }
        return result

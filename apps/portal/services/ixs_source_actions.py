"""Confirm native IXS sheet mutations before exposing their local copies."""

from collections.abc import Callable, Iterable
from typing import Any

from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.daily.services import bee_com, ixs_client, ixs_planning
from apps.daily.services.ixs_store import IxsStore
from apps.datastore.models import SheetSnapshot
from apps.portal.services.account_source_actions import write_lock
from apps.portal.services.aer_source_actions import mirror
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.sheets.store_read_cache import SHEET_IDS_NAME

PENDING = "__ixs_manual_pending__"
RESOURCE_HISTORY = "@resources"
MANUAL_SHEETS = {
    **dict.fromkeys(ixs_client.SHEETS.values(), ixs_client.HEADERS),
    ixs_planning.PLAN_SHEET: ixs_planning.PLAN_HEADERS,
    bee_com.SHEET: bee_com.HEADERS,
    ixs_planning.RESOURCES_SHEET: (),
    ixs_planning.OLD_RESOURCES_SHEET: (),
}
WRITE_METHODS = {
    "ensure_sheet",
    "append_row",
    "write_row",
    "write_cell",
    "delete_row",
    "delete_sheet",
}


@transaction.atomic
def pending(names: Iterable[str], *, clear: bool = False) -> None:
    """An uncertain remote result stays visible across web processes."""
    row = SheetSnapshot.objects.select_for_update().filter(name=PENDING).first()
    values = dict(row.rows) if row else {}
    for name in names:
        if clear:
            values.pop(name, None)
        else:
            values[name] = True
            if name in {"Recursos", "IXS_Recursos_Asignados"}:
                values[RESOURCE_HISTORY] = True
    if values or row:
        mirror(PENDING, values)


class Writer:
    """Forward native mutations unchanged, including old-resource migration."""

    def __init__(self, live: Any) -> None:
        self.live = live
        self.changed: set[str] = set()

    def __getattr__(self, name: str) -> Any:
        target = getattr(self.live, name)
        if name not in WRITE_METHODS:
            return target

        def write(sheet: str, *args: Any, **kwargs: Any) -> Any:
            if sheet not in MANUAL_SHEETS:
                raise ValueError("Unexpected IXS manual sheet")
            if sheet not in self.changed:
                pending([sheet])
                self.changed.add(sheet)
            return target(sheet, *args, **kwargs)

        return write


def execute(
    action: Callable[[IxsStore, tuple[Any, ...]], dict[str, Any]],
    args: tuple[Any, ...],
    *,
    managed: bool = True,
) -> dict[str, Any]:
    """Share the source-sync lock and read back even on partial failure."""
    from apps.portal.services import capture_storage

    if managed and capture_storage.enabled():
        from apps.portal.services.capture_repository import CaptureRepository
        from apps.portal.services.capture_repository import execute as atomic
        from apps.portal.services.financial_sources import LocalSheets

        def invoke():
            repository = CaptureRepository(LocalSheets())
            return action(
                IxsStore(repository, repository, timezone.now()), args
            )

        return atomic(invoke)
    with write_lock(20):
        live = build_sheet_repository(use_store=False)
        writer = Writer(live)
        failures = []
        try:
            result = action(IxsStore(writer, writer, timezone.now()), args)
        finally:
            for name in sorted(writer.changed):
                try:
                    with transaction.atomic():
                        if live.sheet_exists(name):
                            mirror(name, live.read_values(name))
                        else:
                            SheetSnapshot.objects.filter(name=name).delete()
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

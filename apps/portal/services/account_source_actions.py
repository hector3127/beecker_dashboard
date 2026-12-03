"""Keep native account writes with shared locks and no file-cache fallback."""

import logging
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

from django.db import DatabaseError, transaction

from apps.datastore.models import SheetSnapshot
from apps.datastore.services.locks import sync_lock
from apps.ejecutivo.services import account_actions, account_view
from apps.portal.services.operational_pages import Memory
from core.data_cache import read_revision
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.sheets.store_read_cache import save_snapshot
from core.utils.locks import LOCK_TIMEOUT_MESSAGE, LockTimeoutError

logger = logging.getLogger(__name__)


@contextmanager
def write_lock(timeout: float) -> Iterator[None]:
    """Serialize with other DB-mode writes and the existing sheets sync step."""
    deadline = time.monotonic() + timeout
    while True:
        with sync_lock("hojas", 900) as acquired:
            if acquired:
                yield
                return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise LockTimeoutError(LOCK_TIMEOUT_MESSAGE)
        time.sleep(min(0.05, remaining))


def refresh_snapshot(live: Any, sheet: str) -> bool:
    """Mirror actual read-back; never erase a valid snapshot on failure."""
    try:
        values = live.read_values(sheet)
        with transaction.atomic():
            previous = (
                SheetSnapshot.objects.filter(name=sheet)
                .values_list("rows", flat=True)
                .first()
            )
            if previous != values:
                save_snapshot(sheet, values)
        return True
    except (DashboardError, DatabaseError) as error:
        logger.warning(
            "No se actualizó la copia local de %s: %s",
            sheet,
            type(error).__name__,
        )
        return False


def persist_burns(
    reader: Any,
    client: object,
    values: Sequence[tuple[int, float]],
    revision: str,
) -> None:
    """Preserve best-effort MPB BL writes, guarding identity and live values."""
    try:
        with write_lock(account_actions.MPB_LOCK_SECONDS):
            live = build_sheet_repository(use_store=False)
            expected = {
                p["mpbFila"]: p
                for p in account_view.load_mpb_projects(reader, client)
            }

            def verify() -> None:
                if read_revision() != revision:
                    raise account_actions.AccountError(
                        "Las fuentes cambiaron durante la consulta; "
                        "sincroniza antes de guardar MPB."
                    )
                actual = {
                    p["mpbFila"]: p
                    for p in account_view.load_mpb_projects(live, client)
                }
                fields = ("id", "inicio", "fin", "finalizado")
                for row, _ in values:
                    if (
                        row not in expected
                        or row not in actual
                        or any(
                            expected[row][field] != actual[row][field]
                            for field in fields
                        )
                    ):
                        raise account_actions.AccountError(
                            "La fila o las fechas del proyecto cambiaron "
                            "en MPB; se omite el guardado."
                        )

            account_actions.save_burns(live, live, values, verify=verify)
            refresh_snapshot(live, "MPB")
    except DashboardError as error:
        logger.warning(
            "MPB: se calcularon horas, pero no se guardaron en BL: %s",
            error.detail,
        )


class OpportunityWriter:
    """Track an actual append so its source can be read back even on errors."""

    def __init__(self, live: Any) -> None:
        self.live = live
        self.changed: set[str] = set()

    def append_row(self, sheet: str, values: Any) -> None:
        """Keep Google Sheets append semantics; do not retry an append here."""
        self.live.append_row(sheet, values)
        self.changed.add(sheet)

    def __getattr__(self, name: str) -> Any:
        """Forward other repository operations to the real source writer."""
        return getattr(self.live, name)


def save_opportunity(client: object, payload: object) -> dict[str, Any]:
    """Run the native append and mirror the actual source response."""
    with write_lock(account_actions.OPPORTUNITY_LOCK_SECONDS):
        live = build_sheet_repository(use_store=False)
        writer = OpportunityWriter(live)
        result = None
        refreshed = True
        try:
            result = account_actions.save_opportunity(
                (live, writer), client, payload, Memory()
            )
        finally:
            for sheet in writer.changed:
                refreshed = refresh_snapshot(live, sheet) and refreshed
        if not refreshed:
            result = {
                **result,
                "warning": (
                    "La oportunidad se guardó; falta actualizar "
                    "la copia local de la hoja."
                ),
            }
        return result

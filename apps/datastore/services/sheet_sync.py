"""Guarda en la base las hojas de entrada del portal."""

import logging
from collections.abc import Iterable

from django.conf import settings
from django.db import transaction

from core.exceptions import DashboardError
from core.sheets.repository import GoogleSheetRepository
from core.sheets.source_domains import (
    PROFITABILITY_SHEETS,
    profitability_source,
)
from core.sheets.store_read_cache import (
    SHEET_IDS_NAME,
    STORED_SHEETS,
    delete_snapshot,
    save_snapshot,
)

"""BKD.130.007 - Sincronizacion de hojas
Lee de Google, en una sola llamada, las hojas de STORED_SHEETS y las
guarda todas en una transaccion: las pantallas ven el conjunto anterior
hasta que termina y despues el nuevo, nunca una mezcla.
"""

logger = logging.getLogger(__name__)


def default_sheet_names():
    """Retain existing historical personnel copies once HR is configured."""
    from core.sheets.project_classification_archive import retired_catalog

    names = tuple(
        n
        for n in (*STORED_SHEETS, *PROFITABILITY_SHEETS)
        if not retired_catalog(n)
    )
    if not settings.PLANILLA_MASTER_SPREADSHEET_ID:
        return names
    from apps.datastore.models import SheetSnapshot

    preserved = set(
        SheetSnapshot.objects.filter(
            name__in=("Bandas/rol", "Banda salarial"),
            row_count__gt=0,
        ).values_list("name", flat=True)
    )
    return tuple(name for name in names if name not in preserved)


def _profitability_sources(
    repository: GoogleSheetRepository, names: Iterable[str]
) -> list[str]:
    """An error in a new module source never aborts legacy publication."""
    from apps.profitability.sources import save_source, unavailable

    saved = []
    for name in names:
        try:
            if not repository.sheet_exists(name):
                unavailable(name)
                logger.warning("Rentabilidad: la hoja %s no existe.", name)
                continue
            save_source(name, repository.read_values(name))
            saved.append(name)
        except DashboardError as error:
            unavailable(name, str(error))
            logger.warning("Rentabilidad %s: %s", name, error)
    return saved


def sync_sheets(
    repository: GoogleSheetRepository,
    names: Iterable[str] | None = None,
) -> list[str]:
    """
    Guarda las hojas en la base.

    Args:
        repository: Repositorio que lee siempre de Google (sin la base).
        names: Hojas a guardar.

    Returns:
        Las hojas guardadas. Las que no existen en el Spreadsheet se omiten
        y su copia anterior se borra.
    """
    wanted = list(
        dict.fromkeys(default_sheet_names() if names is None else names)
    )
    from core.sheets.project_classification_archive import (
        ARCHIVE_NAME,
        retired_catalog,
    )

    wanted = [
        name
        for name in wanted
        if not retired_catalog(name) and name != ARCHIVE_NAME
    ]
    owned = _profitability_sources(
        repository, [name for name in wanted if profitability_source(name)]
    )
    wanted = [name for name in wanted if not profitability_source(name)]
    if not wanted:
        return owned
    from apps.portal.services.capture_schema import COLLECTIONS
    from apps.portal.services.capture_storage import enabled

    if enabled():
        wanted = [name for name in wanted if name not in COLLECTIONS]
    sheet_ids = repository.sheet_ids()
    if "ROC" in wanted:
        # EVA 4 may provide limits in optional reports. Keep those inputs
        # locally too; absence in the catalog remains a legitimate omission.
        wanted.extend(
            name
            for name in sheet_ids
            if name not in wanted
            and (
                name == "EVA-04 Report"
                or name.startswith("ROC | Desgloce por Bot ")
            )
        )
    present = [name for name in wanted if repository.sheet_exists(name)]
    repository.prefetch(present)
    values = {name: repository.read_values(name) for name in present}
    with transaction.atomic():
        for name, rows in values.items():
            save_snapshot(name, rows)
        for name in wanted:
            if name not in values:
                delete_snapshot(name)
                logger.warning("La hoja %s no existe; no se guardo.", name)
        if any(not profitability_source(name) for name in wanted):
            save_snapshot(
                SHEET_IDS_NAME,
                {
                    name: sheet_id
                    for name, sheet_id in sheet_ids.items()
                    if not profitability_source(name)
                },
            )
        from apps.portal.services.ai_sheet_sources import (
            SHEETS as AI_SHEETS,
        )
        from apps.portal.services.ai_sheet_sources import (
            pending as ai_pending,
        )

        for name in set(wanted).intersection(AI_SHEETS):
            ai_pending(name, clear=True)
        from apps.aer.constants import MANUAL_SHEETS
        from apps.portal.services.aer_source_actions import pending

        if set(wanted).intersection(MANUAL_SHEETS):
            pending(set(wanted).intersection(MANUAL_SHEETS), clear=True)
        from apps.portal.services.ixs_source_actions import (
            MANUAL_SHEETS as IXS_SHEETS,
        )
        from apps.portal.services.ixs_source_actions import (
            pending as ixs_pending,
        )

        if set(wanted).intersection(IXS_SHEETS):
            ixs_pending(set(wanted).intersection(IXS_SHEETS), clear=True)
        from apps.portal.services.azure_manual_sources import (
            SHEETS as AZURE_SHEETS,
        )
        from apps.portal.services.azure_manual_sources import (
            pending as azure_pending,
        )

        if set(wanted).intersection(AZURE_SHEETS):
            azure_pending(set(wanted).intersection(AZURE_SHEETS), clear=True)
        from apps.portal.services.roc_prepared_hours import (
            DEPENDENCIES,
            prepare_months,
        )

        if set(wanted).intersection(DEPENDENCIES):
            prepare_months()
    return present + owned

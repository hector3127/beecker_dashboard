"""Lectura forzada de las hojas que usa GSE."""

from typing import Any

from django.conf import settings

from apps.gse.constants import CONTROL_SHEET, SHEET_ROSTER
from apps.gse.services.base_store import base_sheet_title

"""BKD.100.016 - Lectura forzada de GSE
Apoya al boton Actualizar sin cache: descarta las lecturas guardadas de
el catálogo y, sólo para años con lectura histórica, control y base anual.
La copia de Bandas/rol se conserva para los periodos migrados.
"""

CATALOG_SHEET = "CatalagoProyectos"


def refresh_sheet_reads(reader: Any, year: object) -> None:
    """
    Fuerza a leer de nuevo las hojas que usa GSE.

    Args:
        reader: Repositorio de Sheets de la peticion.
        year: Ano de la base; si no es valido solo se renuevan las demas.
    """
    wanted = {SHEET_ROSTER, CATALOG_SHEET, CONTROL_SHEET}

    from_month = getattr(settings, "PLANILLA_CAPACITY_FROM_MONTH", "2026-12")
    value = str(year).strip()
    if settings.PLANILLA_MASTER_SPREADSHEET_ID and value.isdigit():
        if value + "-12" >= from_month:
            wanted.discard(SHEET_ROSTER)
        if value + "-01" >= from_month:
            wanted.discard(CONTROL_SHEET)

    if (
        isinstance(year, int | str)
        and value
        and not (
            settings.PLANILLA_MASTER_SPREADSHEET_ID
            and value.isdigit()
            and value + "-01" >= from_month
        )
    ):
        wanted.add(base_sheet_title(str(year).strip()))

    reader.forget_reads(
        [name for name in reader.list_sheet_names() if name.strip() in wanted],
    )

"""Coordinacion de las dos consultas de Capacidad instalada."""

import logging
from collections.abc import Callable
from datetime import date
from typing import Any

from django.utils import timezone

from apps.capacidad.constants import SHEET_BANDS, SHEET_MPB, SHEET_RESOURCES
from apps.capacidad.services.capacity_base import (
    CapacitySources,
    build_capacity_base,
    parse_month,
    read_optional_projects,
    to_argument_text,
)
from apps.capacidad.services.daily_hours import (
    ReportLoader,
    build_project_daily_hours,
    is_valid_month,
)
from apps.capacidad.services.mpb_projects import load_optional_mpb_projects
from apps.capacidad.services.project_range import (
    AzureIterationSource,
    resolve_project_range,
)
from apps.capacidad.services.sheet_table import SheetTable, read_sheet_table
from apps.clockify.services.date_ranges import ProjectDateRangeResolver
from apps.dashboard.services.delivery_managers import load_delivery_managers
from core.exceptions import DashboardError, describe_error
from core.sheets import sheet_names
from core.sheets.protocols import SheetReader

"""BKD.050.014 - Orquestador de Capacidad instalada
Equivale a capacidadInstaladaBase(mes) y a
capacidadInstaladaDatosProyecto(id, iteration, mes, forzar).
"""

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

BAND_HEADERS = [["nombre", "recurso"], ["rol"]]
RESOURCE_HEADERS = [
    ["proyecto", "id proyecto", "id proyecto azure"],
    ["nombre del recurso", "recurso", "nombre"],
]


def load_capacity_base(
    build_reader: Callable[[], SheetReader],
    month: object,
    today: date,
) -> JsonObject:
    """
    Lee las hojas y arma las asignaciones del mes.

    Args:
        build_reader: Crea el repositorio de Sheets.
        month: Mes YYYY-MM; vacio para el mes actual.
        today: Fecha local de hoy.

    Returns:
        El resultado de capacidadInstaladaBase() o {"ok": False, "error"}.
    """
    try:
        month_text = parse_month(month, today)
        from apps.portal.services.workforce_capacity import enabled

        use_workforce = enabled(month_text)
        reader = build_reader()
        reader.prefetch(
            [
                *([] if use_workforce else [SHEET_BANDS]),
                SHEET_RESOURCES,
                sheet_names.SHEET_PROJECTS,
                sheet_names.SHEET_PROJECTS_HISTORY,
                SHEET_MPB,
            ],
        )
        mpb_projects, mpb_notice = load_optional_mpb_projects(reader)
        people, aliases, metadata = None, {}, None
        if use_workforce:
            from apps.capacidad.services.workforce_assignments import personnel

            people, aliases, metadata = personnel(month_text)
        sources = CapacitySources(
            bands=(
                SheetTable([], [], 0)
                if use_workforce
                else read_sheet_table(reader, SHEET_BANDS, BAND_HEADERS)
            ),
            resources=read_sheet_table(
                reader,
                SHEET_RESOURCES,
                RESOURCE_HEADERS,
            ),
            projects=read_optional_projects(reader),
            delivery_managers=load_delivery_managers(reader),
            mpb_projects=mpb_projects,
            people=people,
            person_aliases=aliases,
            workforce=metadata,
        )

        result = build_capacity_base(
            sources,
            month_text,
            today.strftime("%Y-%m"),
        )
        if metadata is not None:
            from apps.capacidad.services.capacity_text import (
                normalize_capacity_text,
            )
            from apps.capacidad.services.workforce_assignments import validate

            missing = {
                row["recurso"]
                for row in result["filas"]
                if aliases.get(
                    normalize_capacity_text(row["recurso"]),
                    normalize_capacity_text(row["recurso"]),
                )
                not in people
            }
            metadata["pending"].extend(
                {
                    "name": name,
                    "reason": "Asignación sin persona en Planilla Máster",
                }
                for name in sorted(missing)
            )
            metadata["partial"] = bool(metadata["pending"])
            if metadata["partial"]:
                result["bandasAviso"] = (
                    f"Planilla Máster: {len(metadata['pending'])} pendientes "
                    "de referencia. Las asignaciones conservan sus horas."
                )
            validate(metadata)
    except DashboardError as error:
        logger.warning("Capacidad instalada no disponible: %s", error.detail)
        return {"ok": False, "error": describe_error(error)}

    if mpb_notice:
        logger.warning("Capacidad instalada sin MPB: %s", mpb_notice)
        result["mpbAviso"] = mpb_notice

    return result


def history_range(
    reader: SheetReader, project_id: str
) -> tuple[str, str] | None:
    """Discovery -> Deployment del Historico; None si le falta una fecha."""
    found = ProjectDateRangeResolver(
        reader, timezone.localdate()
    ).resolve_from_history(project_id)

    if found.source != sheet_names.SHEET_PROJECTS_HISTORY:
        return None

    if not (found.start_date and found.end_date):
        return None

    return found.start_date.isoformat(), found.end_date.isoformat()


def load_project_data(
    request: tuple[object, object, object, object],
    build_reader: Callable[[], SheetReader],
    build_azure_source: Callable[[], AzureIterationSource],
    build_report_loader: Callable[[SheetReader], ReportLoader],
) -> JsonObject:
    """
    Calcula las horas reales de un proyecto en el mes.

    Args:
        request: ID, Iteration Path, mes y forzar, tal como llegan del
            frontend.
        build_reader: Crea el repositorio de Sheets.
        build_azure_source: Crea el acceso a Azure DevOps.
        build_report_loader: Crea el lector de reportes de Clockify.

    Returns:
        El resultado de capacidadInstaladaDatosProyecto().
    """
    project_id, iteration_path, month, force_refresh = request
    month_text = to_argument_text(month)

    if not is_valid_month(month_text):
        return {"ok": False, "error": "Mes inválido"}

    project_text = to_argument_text(project_id)
    should_refresh = bool(force_refresh)

    try:
        reader = build_reader()
    except DashboardError as error:
        return {"ok": False, "error": describe_error(error)}

    project_range = resolve_project_range(
        project_text,
        to_argument_text(iteration_path),
        should_refresh,
        lambda: load_optional_mpb_projects(reader)[0],
        build_azure_source,
        lambda project: history_range(reader, project),
    )

    return build_project_daily_hours(
        project_text,
        month_text,
        should_refresh,
        project_range,
        build_report_loader(reader),
    )

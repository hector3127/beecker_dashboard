"""Coordinacion del detalle y del dashboard ejecutivo de un proyecto."""

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any

from django.conf import settings

from apps.azure_devops.services.project_resolver import resolve_azure_project
from apps.ejecutivo.services.azure_stages import (
    count_work_items,
    infer_sprint,
)
from apps.ejecutivo.services.current_schedule import load_current_schedule
from apps.ejecutivo.services.fallback_project import fallback_project_row
from apps.ejecutivo.services.ixb_summary import (
    AzureLookup,
    list_azure_projects,
    load_work_items,
)
from apps.ejecutivo.services.project_dashboard import (
    MILESTONE_SERVICES,
    ExecutiveSources,
    build_executive_dashboard,
)
from apps.ejecutivo.services.project_detail import (
    ProjectDetailSources,
    build_category_distribution,
    build_error_detail,
    build_project_detail,
    build_role_breakdown,
    find_project_row,
)
from apps.ejecutivo.services.project_hours import (
    ProjectEntriesLoader,
    load_hierarchy_entries,
)
from apps.ejecutivo.services.summary_project import (
    prefer_summary_row,
    summary_project_closure,
    summary_project_row,
    summary_stage_counts,
)
from core.exceptions import (
    DashboardError,
    InvalidRequestError,
    SheetsError,
    describe_error,
)
from core.sheets import sheet_names
from core.sheets.protocols import SheetReader
from core.time_entries.models import TimeEntry
from core.time_entries.resource_rates import load_band_info_by_resource
from core.utils.cell_types import SheetRow
from core.utils.text import to_text

"""BKD.040.014 - Orquestador del proyecto
Equivale a getDetalleProyectoCompleto(id) y a
getDashboardEjecutivoProyecto(id): lee las hojas, obtiene las horas y
regresa la respuesta o el error con la forma del original.
"""

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

PortfolioLoader = Callable[[], tuple[TimeEntry, ...]]


def load_project_detail(
    reader: SheetReader,
    project_id: str,
    load_project_entries: ProjectEntriesLoader,
    now: datetime,
    extra_project_row: SheetRow | None = None,
) -> JsonObject:
    """
    Calcula el detalle por recurso del proyecto.

    Args:
        reader: Repositorio de lectura de Sheets.
        project_id: ID interno del proyecto.
        load_project_entries: Descarga los registros de un proyecto.
        now: Fecha y hora local actual.
        extra_project_row: Ficha de un proyecto que no esta en Proyectos.

    Returns:
        El detalle, o la respuesta vacia con errorServidor.
    """
    try:
        project_rows = read_optional_rows(reader, sheet_names.SHEET_PROJECTS)
        project_rows, summary_row = prefer_summary_row(project_rows, project_id)
        if extra_project_row is not None:
            project_rows = [*project_rows, extra_project_row]
        elif find_project_row(project_rows, project_id) is None:
            summary_row = summary_project_row(project_id)
            if summary_row is not None:
                project_rows = [*project_rows, summary_row]

        sources = ProjectDetailSources(
            project_rows=project_rows,
            resource_rows=(
                reader.read_as_objects(sheet_names.SHEET_RESOURCES)
                if reader.sheet_exists(sheet_names.SHEET_RESOURCES)
                else []
            ),
            include_unassigned=True,
            entries=load_hierarchy_entries(
                project_id,
                project_rows,
                load_project_entries,
            ),
            band_info=load_band_info_by_resource(reader),
        )

        from apps.ejecutivo.services.project_resource_roles import (
            enrich_resource_roles,
        )

        result = build_project_detail(project_id, sources, now)
        enrich_resource_roles(project_id, result["filas"])
        result["porRol"] = build_role_breakdown(result["filas"])
        result["distribucionCategoria"] = build_category_distribution(
            result["filas"], result["totales"]["horasReales"]
        )
        from apps.ejecutivo.services.project_workforce_reference import (
            enrich_workforce_reference,
        )

        reference = enrich_workforce_reference(result["filas"], sources.entries)
        if reference is not None:
            result["planilla"] = reference
        return result
    except DashboardError as error:
        logger.warning("Detalle de %s no disponible: %s", project_id, error)
        return build_error_detail(project_id, describe_error(error))


def load_executive_dashboard(
    reader: SheetReader,
    project_id: str,
    loaders: tuple[ProjectEntriesLoader, PortfolioLoader],
    now: datetime,
    azure: AzureLookup | None = None,
) -> JsonObject:
    """
    Calcula el dashboard ejecutivo del proyecto.

    Args:
        reader: Repositorio de lectura de Sheets.
        project_id: ID exacto del proyecto.
        loaders: Horas de un proyecto y horas de todo el portafolio.
        now: Fecha y hora local actual.
        azure: Acceso a Azure DevOps, si esta configurado.

    Returns:
        El dashboard, o {"errorServidor", "proyecto": None}.
    """
    load_project_entries, load_portfolio_entries = loaders

    try:
        project_rows = read_optional_rows(reader, sheet_names.SHEET_PROJECTS)
        project_rows, summary_row = prefer_summary_row(project_rows, project_id)

        project_row = find_project_row(project_rows, project_id)
        history_rows = read_optional_rows(
            reader,
            sheet_names.SHEET_PROJECTS_HISTORY,
        )
        extra_row = None

        if project_row is None:
            extra_row = summary_project_row(project_id)
            if extra_row is None:
                extra_row = fallback_project_row(
                    reader, project_id, history_rows
                )

        if project_row is None:
            project_row = extra_row

        if project_row is None:
            raise InvalidRequestError(
                f'No se encontro el proyecto "{project_id}" en la hoja '
                + (
                    "Proyectos, en Azure Summary, en MPB "
                    "ni en Historico_Proyectos."
                    if settings.AZURE_STORE_ENABLED
                    else "Proyectos, en MPB ni en Historico_Proyectos."
                ),
            )

        if extra_row is not None:
            project_rows = [*project_rows, extra_row]

        portfolio_entries = load_portfolio_entries()
        sources = ExecutiveSources(
            project_rows=project_rows,
            project_values=(
                reader.read_values(sheet_names.SHEET_PROJECTS)
                if reader.sheet_exists(sheet_names.SHEET_PROJECTS)
                else []
            ),
            history_rows=history_rows,
            history_values=(
                reader.read_values(sheet_names.SHEET_PROJECTS_HISTORY)
                if reader.sheet_exists(sheet_names.SHEET_PROJECTS_HISTORY)
                else []
            ),
            portfolio_entries=portfolio_entries,
            detail=load_project_detail(
                reader,
                project_id,
                load_project_entries,
                now,
                extra_row,
            ),
            risk_rows=(
                read_optional_rows(reader, sheet_names.SHEET_RISKS)
                if project_row.get("_fuente") == "Azure Summary"
                else reader.read_as_objects(sheet_names.SHEET_RISKS)
            ),
            pending_rows=read_optional_rows(
                reader,
                sheet_names.SHEET_MINUTES_PENDING,
            ),
            azure_closure=summary_project_closure(project_id),
            current_schedule=(
                load_current_schedule(azure, project_id, now)
                if azure is not None
                and MILESTONE_SERVICES.match(
                    to_text(
                        project_row.get("Servicio")
                        or project_row.get("Service")
                    )
                    .strip()
                    .lower()
                )
                else None
            ),
            stage_work_items=load_stage_work_items(
                azure,
                project_id,
                project_row,
            ),
        )

        return build_executive_dashboard(project_id, sources, now)
    except DashboardError as error:
        logger.warning("Ejecutivo de %s no disponible: %s", project_id, error)
        return {"errorServidor": describe_error(error), "proyecto": None}


def load_stage_work_items(
    azure: AzureLookup | None,
    project_id: str,
    project: SheetRow,
) -> dict[str, tuple[int, int]]:
    """
    Cuenta los work items cerrados y totales por etapa en Azure.

    Solo consulta Azure en servicios con etapas (IxB, RaaS, SaaS).

    Args:
        azure: Acceso a Azure DevOps, si esta configurado.
        project_id: ID exacto del proyecto.
        project: Fila de Proyectos.

    Returns:
        Etapa en minusculas (y "general") -> (cerrados, total); vacio
        sin Azure.
    """
    published = summary_stage_counts(project_id)
    if published is not None:
        return published
    service = to_text(project.get("Servicio") or project.get("Service"))

    if azure is None or not MILESTONE_SERVICES.match(service.strip().lower()):
        return {}

    azure_project = resolve_azure_project(
        project_id,
        list_azure_projects(azure),
    )
    work_items = load_work_items(azure, azure_project)

    if not work_items:
        return {}

    counts = count_work_items(work_items, [infer_sprint(project_id)])

    return {
        stage: (counts[stage]["cerrados"], counts[stage]["total"])
        for stage in ("discovery", "development", "deployment", "general")
    }


def read_optional_rows(reader: SheetReader, sheet_name: str) -> list[SheetRow]:
    """
    Lee una hoja que puede no existir o fallar.

    Args:
        reader: Repositorio de lectura de Sheets.
        sheet_name: Nombre de la hoja.

    Returns:
        Las filas, o lista vacia si no se pudo leer.
    """
    try:
        return reader.read_as_objects(sheet_name)
    except SheetsError as error:
        logger.info("Hoja %s omitida: %s", sheet_name, error.detail)
        return []

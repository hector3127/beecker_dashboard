"""Funciones del resumen ejecutivo expuestas al frontend por RPC."""

import logging
from datetime import date
from typing import Any

from django.core.cache import cache
from django.utils import timezone

from apps.azure_devops.exceptions import AzureDevOpsConfigurationError
from apps.azure_devops.gateway import AzureDevOpsGateway
from apps.clockify.exceptions import ClockifyProjectError
from apps.clockify.provider import build_clockify_loader
from apps.clockify.services.time_entry_loader import ClockifyTimeEntryLoader
from apps.ejecutivo.constants import (
    MPB_COLUMN_COUNT,
    SHEET_MPB,
    SUMMARY_CACHE_SECONDS,
)
from apps.ejecutivo.services.aer_tym_consumption import (
    JsonObject,
    build_consumption_items,
)
from apps.ejecutivo.services.aer_tym_summary import build_aer_tym_summary
from apps.ejecutivo.services.ixb_rules import (
    is_finished_in_history,
    read_project_id,
)
from apps.ejecutivo.services.ixb_summary import (
    IxbSources,
    build_ixb_summary,
    group_by_base,
)
from apps.ejecutivo.services.project_dashboard import (
    build_history_block_rows,
)
from apps.ejecutivo.services.project_detail import build_error_detail
from apps.ejecutivo.services.project_orchestrator import (
    load_executive_dashboard,
    load_project_detail,
)
from core.exceptions import DashboardError, describe_error
from core.rpc.registry import register_rpc
from core.sheets import sheet_names
from core.sheets.factory import build_sheet_repository
from core.sheets.protocols import SheetReader
from core.time_entries.models import TimeEntry
from core.utils.text import extract_base_id, to_text

"""BKD.040.006 - RPC del resumen ejecutivo
Registra obtenerResumenAERTYMMPB, obtenerConsumosResumenAERTYMMPB y
obtenerResumenIXBRaaS con los mismos nombres y respuestas que en Apps
Script.
"""

logger = logging.getLogger(__name__)

SUMMARY_CACHE_KEY = "ejecutivo:aer_tym:v1"

DETAIL_SHEETS = [
    sheet_names.SHEET_PROJECTS,
    sheet_names.SHEET_RESOURCES,
    sheet_names.SHEET_SALARY_BANDS,
    sheet_names.SHEET_MASTER_RATES,
]


@register_rpc("obtenerResumenAERTYMMPB")
def get_aer_tym_summary() -> JsonObject:
    """
    Devuelve los proyectos AER/T&M en progreso de la hoja MPB.

    Returns:
        {"ok", "filas", "fuente"} o {"ok": False, "error"}.
    """
    from apps.portal.services import operational_results

    try:
        return load_aer_tym_summary(
            operational_results.reader()
            if operational_results.enabled()
            else build_sheet_repository()
        )
    except DashboardError as error:
        logger.warning("Resumen AER/T&M no disponible: %s", error.detail)
        return {"ok": False, "error": error.build_message()}


@register_rpc("obtenerConsumosResumenAERTYMMPB")
def get_aer_tym_consumption(project_ids: object = None) -> JsonObject:
    """
    Calcula en Clockify las horas consumidas de hasta dos proyectos.

    Args:
        project_ids: Lista de IDs de proyecto.

    Returns:
        {"ok": True, "items": [...]} o {"ok": False, "error"}.
    """
    from apps.portal.services import operational_results

    if operational_results.enabled():
        from apps.ejecutivo.services.mpb_values import normalize_mpb

        prepared = operational_results.read("eva3") or {}
        requested = project_ids[:2] if isinstance(project_ids, list) else []
        known = {
            normalize_mpb(item["id"]): item
            for item in prepared.get("items", [])
        }
        return {
            "ok": True,
            "items": [
                known.get(
                    normalize_mpb(str(pid)),
                    {
                        "id": str(pid),
                        "error": "Proyecto no vigente en MPB"
                        if prepared
                        else "Consumo pendiente de preparar.",
                    },
                )
                for pid in requested
            ],
        }
    try:
        repository = build_sheet_repository()
        summary = load_aer_tym_summary(repository)
        loader = build_clockify_loader(repository)
    except DashboardError as error:
        return {"ok": False, "error": error.build_message()}

    def load_entries(
        project_id: str,
        date_range: tuple[date, date],
    ) -> list[TimeEntry]:
        return loader.load_project(project_id, date_range)

    requested_ids = project_ids if isinstance(project_ids, list) else []

    return {
        "ok": True,
        "items": build_consumption_items(
            requested_ids,
            summary["filas"],
            load_entries,
            timezone.localdate(),
        ),
    }


def load_aer_tym_summary(reader: SheetReader) -> JsonObject:
    """
    Lee el resumen AER/T&M, con cache de 90 segundos.

    Args:
        reader: Repositorio de lectura de Sheets.

    Returns:
        El resumen AER/T&M.
    """
    from apps.portal.services import operational_results

    if operational_results.enabled():
        prepared = operational_results.read("eva3")
        return (
            prepared["summary"]
            if prepared
            else _calculate_aer_tym_summary(reader)
        )
    cached_summary = cache.get(SUMMARY_CACHE_KEY)

    if isinstance(cached_summary, dict):
        return cached_summary

    summary = _calculate_aer_tym_summary(reader)
    cache.set(SUMMARY_CACHE_KEY, summary, SUMMARY_CACHE_SECONDS)
    return summary


def _calculate_aer_tym_summary(reader: SheetReader) -> JsonObject:
    """Native MPB projection without a cache or a remote client."""
    if not reader.sheet_exists(SHEET_MPB):
        return {"ok": True, "filas": [], "fuente": "MPB"}

    mpb_values = [
        list(row[:MPB_COLUMN_COUNT]) for row in reader.read_values(SHEET_MPB)
    ]
    summary = build_aer_tym_summary(mpb_values, timezone.localdate())
    return summary


@register_rpc("obtenerResumenIXBRaaS")
def get_ixb_raas_summary() -> JsonObject:
    """
    Devuelve la tabla IXB/RaaS con sus pivotes por Delivery Manager.

    Returns:
        {"ok", "filas", "pivoteServicio", "pivoteStatus"} o el error.
    """
    return load_ixb_raas_summary(closed=False)


def load_ixb_raas_summary(closed: bool = False) -> JsonObject:
    """
    Arma la tabla IXB/RaaS de proyectos activos o de los ya cerrados.

    Args:
        closed: True para listar solo los proyectos cerrados en el historico.

    Returns:
        {"ok", "filas", "pivoteServicio", "pivoteStatus"} o el error.
    """
    try:
        repository = build_sheet_repository()
        history_rows = (
            build_history_block_rows(
                repository.read_values(sheet_names.SHEET_PROJECTS_HISTORY),
                [],
            )
            if repository.sheet_exists(sheet_names.SHEET_PROJECTS_HISTORY)
            else []
        )
        project_rows = repository.read_as_objects(
            sheet_names.SHEET_PROJECTS_HISTORY
            if closed
            else sheet_names.SHEET_PROJECTS
        )
        if closed:
            from core.utils.text import get_flexible_value

            normalized = {}
            for row in project_rows:
                pid = str(
                    get_flexible_value(row, ["Project ID", "ID_Proyecto"]) or ""
                ).strip()
                status = (
                    str(get_flexible_value(row, ["Status", "Estado"]) or "")
                    .strip()
                    .upper()
                )
                if not pid or status not in {
                    "COMPLETED",
                    "COMPLETADO",
                    "CANCELLED",
                    "CANCELED",
                    "CANCELADO",
                }:
                    continue
                normalized[pid.casefold()] = {
                    **row,
                    "ID_Proyecto": pid,
                    "Nombre": get_flexible_value(
                        row, ["Project Name", "Nombre"]
                    ),
                    "Budget_Hrs": get_flexible_value(
                        row, ["Budget", "Budget_Hrs"]
                    ),
                }
            project_rows = list(normalized.values())
        from apps.ejecutivo.services.ixb_history import (
            resolve_closed_period,
            resolve_history_period,
        )

        resolver = resolve_closed_period if closed else resolve_history_period
        today = timezone.localdate()
        eligible_ids = {
            read_project_id(row).casefold()
            for row in project_rows
            if read_project_id(row)
            and resolver(history_rows, read_project_id(row), today).active
        }
        project_rows = [
            row
            for row in project_rows
            if read_project_id(row).casefold() in eligible_ids
        ]
        project_entries = LazyProjectEntries(repository)
        project_entries.prefetch(
            [
                read_project_id(row)
                for group_rows in group_by_base(project_rows).values()
                for row in group_rows
            ],
        )
        sources = IxbSources(
            project_rows=project_rows,
            history_rows=history_rows,
            load_project_entries=project_entries,
            azure=build_optional_azure_gateway(),
        )

        return build_ixb_summary(
            sources,
            timezone.localtime().replace(tzinfo=None),
            closed,
        )
    except DashboardError as error:
        logger.warning("Resumen IXB/RaaS no disponible: %s", error.detail)
        return {
            "ok": False,
            "error": error.build_message(),
            "filas": [],
            "pivoteServicio": [],
            "pivoteStatus": [],
        }


@register_rpc("getDetalleProyectoCompleto")
def get_project_detail(project_id: object = "") -> JsonObject:
    """
    Devuelve el detalle por recurso de un proyecto.

    Args:
        project_id: ID interno del proyecto.

    Returns:
        El mismo objeto que getDetalleProyectoCompleto().
    """
    clean_id = read_argument_id(project_id)

    try:
        repository = build_sheet_repository()
    except DashboardError as error:
        return build_error_detail(clean_id, describe_error(error))

    repository.prefetch(DETAIL_SHEETS)

    return load_project_detail(
        repository,
        clean_id,
        LazyProjectEntries(repository),
        timezone.localtime().replace(tzinfo=None),
    )


@register_rpc("getDashboardEjecutivoProyecto")
def get_executive_dashboard(project_id: object = "") -> JsonObject:
    """
    Devuelve el dashboard ejecutivo de un proyecto.

    Args:
        project_id: ID exacto del proyecto en la hoja Proyectos.

    Returns:
        El mismo objeto que getDashboardEjecutivoProyecto().
    """
    clean_id = read_argument_id(project_id)
    from apps.portal.services import operational_results

    if operational_results.enabled():
        from apps.portal.services.entity_prepared import project

        return project(clean_id)
    return _calculate_executive_dashboard(clean_id)


def _calculate_executive_dashboard(
    clean_id: str,
    *,
    repository: Any = None,
    project_loader: Any = None,
    azure: Any = None,
) -> JsonObject:
    """Original builder; explicit local sources avoid cache/network fallback."""
    try:
        if repository is None:
            repository = build_sheet_repository()
    except DashboardError as error:
        return {"errorServidor": describe_error(error), "proyecto": None}

    repository.prefetch(
        [
            *DETAIL_SHEETS,
            sheet_names.SHEET_PROJECTS_HISTORY,
            sheet_names.SHEET_RISKS,
            sheet_names.SHEET_MINUTES_PENDING,
        ],
    )

    if project_loader is None:
        project_loader = LazyProjectEntries(repository)
    selected_entries = {}

    def load_selected_entries(project_id: str) -> Any:
        if project_id not in selected_entries:
            selected_entries[project_id] = project_loader.full(project_id)
        return selected_entries[project_id]

    def load_portfolio_entries() -> tuple[TimeEntry, ...]:
        return tuple(load_selected_entries(clean_id))

    result = load_executive_dashboard(
        repository,
        clean_id,
        (load_selected_entries, load_portfolio_entries),
        timezone.localtime().replace(tzinfo=None),
        azure if azure is not None else build_optional_azure_gateway(),
    )
    if (
        result.get("proyecto") is not None
        and "cierreAzure" not in result["proyecto"]
        and is_closed_in_history(
            repository,
            clean_id,
        )
    ):
        # Mismo criterio que EVA: Completed en el historico con fecha pasada.
        result["cerrado"] = True

    return result


def is_closed_in_history(repository: SheetReader, project_id: str) -> bool:
    """True si el historico ya marca el proyecto como Completed (como EVA)."""
    try:
        if not repository.sheet_exists(sheet_names.SHEET_PROJECTS_HISTORY):
            return False
        history_rows = build_history_block_rows(
            repository.read_values(sheet_names.SHEET_PROJECTS_HISTORY),
            [],
        )
    except DashboardError:
        return False

    return is_finished_in_history(
        history_rows,
        project_id,
        extract_base_id(project_id),
        timezone.localdate(),
    )


def read_argument_id(project_id: object) -> str:
    """
    Convierte el ID recibido del frontend a texto.

    Args:
        project_id: Valor enviado por el panel.

    Returns:
        El ID como texto (vacio si no llego).
    """
    if isinstance(project_id, str | int | float | bool) or project_id is None:
        return to_text(project_id)

    return str(project_id)


class LazyProjectEntries:
    """Crea el cargador de Clockify solo cuando se necesita."""

    def __init__(
        self, reader: SheetReader, loader: ClockifyTimeEntryLoader | None = None
    ) -> None:
        self._reader = reader
        self._loader: ClockifyTimeEntryLoader | None = loader

    def prefetch(self, project_ids: list[str]) -> None:
        """
        Descarga en paralelo las horas de varios proyectos.

        Sin Clockify configurado no hace nada: cada proyecto reportara el
        error al consultarse.

        Args:
            project_ids: IDs internos a precargar.
        """
        try:
            self._get_loader().prefetch_projects(project_ids)
        except DashboardError as error:
            logger.info("Precarga de Clockify omitida: %s", error.detail)

    def full(self, project_id: str) -> list[TimeEntry]:
        """Todas las horas del proyecto, aunque MPB repita su ID."""
        return self._load_with_summary_range(project_id, full_span=True)

    def __call__(self, project_id: str) -> list[TimeEntry]:
        """
        Lee las horas de un proyecto con su rango de MPB o historico.

        Args:
            project_id: ID interno del proyecto.

        Returns:
            Los registros de Clockify del proyecto.
        """
        return self._load_with_summary_range(project_id)

    def _load_with_summary_range(
        self, project_id: str, *, full_span: bool = False
    ) -> list[TimeEntry]:
        """Conserva la carga existente y respalda rangos ausentes con Azure."""
        from apps.ejecutivo.services.summary_project import summary_project_row

        loader = self._get_loader()
        row = summary_project_row(project_id)
        if (
            row
            and str(row.get("Servicio", "")).upper() in {"IXB", "RAAS", "SAAS"}
            and row.get("Fecha_Inicio")
            and row.get("Fecha_Fin_Estimada")
        ):
            from apps.portal.services.capacity_cutoff import source_date

            start = date.fromisoformat(str(row["Fecha_Inicio"]))
            finish = min(
                date.fromisoformat(str(row["Fecha_Fin_Estimada"])),
                source_date(),
            )
            return loader.load_project(
                project_id, (start, finish), authoritative_range=True
            )
        try:
            return loader.load_project(project_id, full_span=full_span)
        except ClockifyProjectError:
            row = summary_project_row(project_id)
            if (
                not row
                or not row["Fecha_Inicio"]
                or not row["Fecha_Fin_Estimada"]
            ):
                raise
            start = date.fromisoformat(str(row["Fecha_Inicio"]))
            finish = date.fromisoformat(str(row["Fecha_Fin_Estimada"]))
            return loader.load_project(
                project_id, (start, finish), authoritative_range=True
            )

    def _get_loader(self) -> ClockifyTimeEntryLoader:
        """Crea el cargador de Clockify la primera vez que se usa."""
        if self._loader is None:
            self._loader = build_clockify_loader(self._reader)

        return self._loader


def build_optional_azure_gateway() -> AzureDevOpsGateway | None:
    """
    Crea el acceso a Azure; sin configuracion el resumen sigue sin Azure.

    Returns:
        El acceso a Azure DevOps, o None si no esta configurado.
    """
    try:
        return AzureDevOpsGateway()
    except AzureDevOpsConfigurationError as error:
        logger.info("Resumen IXB/RaaS sin Azure: %s", error.detail)
        return None

"""Carga de GSE (Clockify) para Facturabilidad, sin escribir nada."""

import logging
from dataclasses import dataclass, field
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.gse.constants import BILLABLE
from apps.gse.services.base_store import build_base_store, build_connection
from apps.gse.services.cells import norm
from apps.gse.services.clockify_month import MonthReportLoader
from apps.gse.services.month_report import GseContext, get_month
from apps.portal.constants import (
    FACTURABILITY_CACHE_PREFIX,
    FACTURABILITY_CACHE_SECONDS,
)
from apps.portal.services import operational_results
from apps.portal.services.roster import apply_roster, attach_month_roster
from core.exceptions import DashboardError, describe_error
from core.sheets.factory import build_sheet_repository

"""BKD.120.024 - Cargador de Facturabilidad
Desde el corte de migración lee Planilla y horas locales de Clockify.
La ruta histórica conserva la plantilla anterior y su alcance aprobado.
Los resultados preparados viven en la base; el modo compatible conserva
la caché temporal. No escribe fuentes de Sheets durante una consulta.
"""

logger = logging.getLogger(__name__)

GSE_SOURCE_API = "api"
FIRST_MONTH = 1


@dataclass(frozen=True, slots=True)
class MonthSources:
    """Horas de GSE (por area, persona y categoria) de un mes."""

    month: str
    gse: dict[str, Any] = field(default_factory=dict)
    error: str = ""


def facturable_services(month: str) -> list[str]:
    """Servicios del histórico GSE; SaaS deja de contar en septiembre 2026."""
    services = ["AER", "TYM", "IXB", "RAAS"]
    if month >= "2026-10":
        services.append("OTROS")
    if month <= "2026-08":
        services.append("SAAS")
    return services


def read_gse_month(month: str, *, from_store: bool = False) -> dict[str, Any]:
    """
    Lee un mes de GSE desde Clockify sin escribir en Sheets.

    Args:
        month: Mes valido YYYY-MM.
        from_store: Lee las horas sincronizadas en la base local.

    Returns:
        El resultado de gseObtenerMes o {"ok": False, "error"}.
    """
    from apps.portal.services.workforce_capacity import enabled

    if enabled(month):
        return _read_workforce_month(month)
    try:
        durable = operational_results.enabled()
        reader = (
            operational_results.reader()
            if durable
            else build_sheet_repository()
        )
        if durable:
            from apps.datastore.services.stored_base import is_synced
            from apps.gse.exceptions import GseError

            if not is_synced(month):
                raise GseError("El mes de Clockify no está sincronizado.")
        connection = build_connection(
            settings.CLOCKIFY_API_KEY,
            settings.CLOCKIFY_WORKSPACE_ID,
        )
        store = build_base_store(reader, connection, timezone.now())
        loader = MonthReportLoader(
            (
                settings.CLOCKIFY_API_KEY,
                settings.CLOCKIFY_WORKSPACE_ID,
                settings.TIME_ZONE,
            ),
            (store, connection, cache),
            persist=None,
        )

        def local_hours(key, _force, user_ids):
            from apps.datastore.services.stored_base import read_hour_records

            return read_hour_records(key, user_ids)

        from apps.portal.services.capacity_cutoff import (
            cutoff_for,
            read_hours_at_cutoff,
        )

        def cutoff_hours(key, _force, user_ids):
            return read_hours_at_cutoff(key, user_ids)

        context = GseContext(
            reader,
            store,
            cutoff_hours
            if cutoff_for(month)
            else local_hours
            if from_store or durable
            else loader,
            use_clockify_billable=True,
            all_project_hours_billable=month <= "2026-09",
        )
    except DashboardError as error:
        return {"ok": False, "mes": month, "error": describe_error(error)}

    result = get_month(context, (month, GSE_SOURCE_API, False, ""))
    if result.get("ok") is not True:
        return result
    result["serviciosFacturables"] = facturable_services(month)
    try:
        result = attach_month_roster(
            {**result, "capacidadInicial": True}, reader, month
        )
        from apps.portal.services.capacity_cutoff import cut_roster

        result = cut_roster(result, month)
        from apps.portal.services.operations_live import live_gse

        result = live_gse(result, month, reader)
        if (
            month == "2026-10"
            and result.get("plantilla")
            and isinstance(result.get("detalle"), list)
        ):
            _apply_october_aer_adjustments(result)
        return result
    except DashboardError as error:
        return {"ok": False, "mes": month, "error": describe_error(error)}


def _apply_october_aer_adjustments(result):
    """Aplica los ajustes de AER del reporte de referencia de octubre."""
    detail = result["detalle"]
    people = {norm(person["nombre"]): person for person in result["plantilla"]}
    for name, amount, target in (
        ("Kenhya Madrigal Lara", 86, False),
        ("Victor Santiago Ruiz", 176, True),
    ):
        person = people.get(norm(name))
        if person is None:
            continue
        if target:
            amount -= sum(
                row["horas"]
                for row in detail
                if norm(row["recurso"]) == norm(name)
                and row["servicio"].upper() == "AER"
                and BILLABLE in row["categorias"]
            )
        if amount:
            detail.append(
                {
                    "recurso": person["nombre"],
                    "area": person["rol"],
                    "servicio": "AER",
                    "horas": amount,
                    "categorias": [BILLABLE],
                    "proyecto": "Ajuste aprobado de octubre",
                }
            )


def _read_workforce_month(month: str) -> dict[str, Any]:
    """Use the same local execution population as installed capacity."""
    from apps.portal.services.financial_sources import LocalSheets
    from apps.portal.services.operations_live import live_gse

    try:
        result = live_gse(
            {
                "ok": True,
                "mes": month,
                "capacidadInicial": True,
                "serviciosFacturables": facturable_services(month),
            },
            month,
            operational_results.reader()
            if operational_results.enabled()
            else LocalSheets(),
        )
        workforce = result.get("workforce")
        if not workforce:
            return {
                "ok": False,
                "mes": month,
                "error": "El mes de Clockify no está sincronizado.",
            }
        result["plantillaAviso"] = (
            "Plantilla y vigencias de Planilla Máster; horas de Clockify "
            "con el mismo alcance que Capacidad instalada."
        )
        if workforce["partial"]:
            return {
                **result,
                "ok": False,
                "error": "Planilla Máster tiene pendientes de identidad, "
                "vigencia o actualización. Revisa Capacidad instalada.",
            }
        return result
    except DashboardError as error:
        return {"ok": False, "mes": month, "error": describe_error(error)}


def _month_cache_key(month: str) -> str:
    """Include HR revisions without invalidating historical source keys."""
    from apps.portal.services.workforce_capacity import enabled, signature

    value = f"{FACTURABILITY_CACHE_PREFIX}{month}"
    if enabled(month):
        import hashlib
        import json

        value += (
            ":hr:v2:"
            + hashlib.sha256(
                json.dumps(signature(), sort_keys=True).encode()
            ).hexdigest()
        )
    return value


def load_month_sources(month: str) -> MonthSources:
    """
    Lee las horas de GSE de un mes.

    Args:
        month: Mes valido YYYY-MM.

    Returns:
        Los datos del mes; con error si GSE no se pudo leer.
    """
    if operational_results.enabled():
        saved = operational_results.read("facturability", {"month": month})
        if saved is not None:
            return MonthSources(month, saved["gse"], saved["error"])
        if operational_results.draft() is None:
            return MonthSources(
                month, error="Facturabilidad pendiente de preparar."
            )
        return _calculate_month_sources(month)
    key = _month_cache_key(month)
    cached = cache.get(key)

    if isinstance(cached, MonthSources):
        return cached
    result = _calculate_month_sources(month)
    if not result.error:
        cache.set(key, result, FACTURABILITY_CACHE_SECONDS)
    return result


def _calculate_month_sources(month: str) -> MonthSources:
    """Native roster, corrections and GSE calculations without file storage."""
    from apps.datastore.models import FacturabilityCorrection
    from apps.datastore.services.stored_base import month_start
    from apps.portal.services.facturability_corrections import corrected_source

    corrected = FacturabilityCorrection.objects.filter(
        month=month_start(month)
    ).exists()
    gse = (
        read_gse_month(month, from_store=corrected)
        if corrected
        else read_gse_month(month)
    )

    if gse.get("ok") is not True:
        error = f"GSE: {gse.get('error') or 'sin datos'}"
        logger.warning("Facturabilidad %s incompleta: %s", month, error)

        return MonthSources(month=month, error=error)

    if corrected:
        gse = corrected_source(gse, month)
    people = gse.get("plantilla")
    if isinstance(people, list):
        gse = apply_roster(gse, people)
    result = MonthSources(month=month, gse=gse)
    return result


def year_months(month: str) -> list[str]:
    """
    Meses del ano hasta el mes elegido.

    Args:
        month: Mes valido YYYY-MM.

    Returns:
        ["2026-01", ..., month].
    """
    year, last = month[:4], int(month[5:7])

    return [f"{year}-{number:02d}" for number in range(FIRST_MONTH, last + 1)]


def load_year_sources(month: str) -> list[MonthSources]:
    """
    Lee de enero al mes elegido.

    Args:
        month: Mes valido YYYY-MM.

    Returns:
        Los datos de cada mes, en orden.
    """
    return [load_month_sources(item) for item in year_months(month)]


def peek_month_sources(month: str) -> MonthSources | None:
    """
    Datos de un mes solo si ya estan en cache (no lee Sheets).

    Args:
        month: Mes valido YYYY-MM.

    Returns:
        Los datos guardados, o None.
    """
    if operational_results.enabled():
        saved = operational_results.read("facturability", {"month": month})
        return (
            MonthSources(month, saved["gse"], saved["error"])
            if saved is not None
            else None
        )
    cached = cache.get(_month_cache_key(month))

    return cached if isinstance(cached, MonthSources) else None

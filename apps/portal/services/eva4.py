"""Servicios de automatizacion, renovaciones y procesos de la hoja ROC."""

from collections import Counter
from datetime import date
from typing import Any

from django.core.cache import cache
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.gse.services.cells import norm
from apps.portal.services import operational_results
from apps.portal.services.eva4_hours import (
    apply_limits,
    enrich_hours,
    resolve_month,
    task_key,
)
from apps.portal.services.eva4_index import load_hour_index, use_store
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.utils.dates import to_datetime

# Primer mes con horas de Clockify en la base: limite inferior del selector.
FIRST_MONTH = date(2024, 8, 1)
MONTH_NAMES = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)

SERVICES = ("SAAS", "RAAS", "ROC", "T M", "GARANTIA")
# norm() convierte «T&M» en «T M»; se vuelve a escribir al mostrarlo.
LABELS = {
    "SAAS": "SaaS",
    "RAAS": "RaaS",
    "T M": "T&M",
    "GARANTIA": "Garantía",
}
FIELDS = {
    "manager": ("Delivery Manager",),
    "country": ("Country",),
    "client": ("Client", "Cliente"),
    "project_id": ("ROC ID", "ID Project", "ID_Project"),
    "bot_id": ("BOT ID",),
    "service": ("Service",),
    "process": ("Process Name",),
    "status": ("Status ROC", "Status"),
    "start": ("Start",),
    "finish": ("Finish",),
    "average_limit": ("Tope Mensual", "Average Limit"),
    "invested_hours": ("Horas Reales", "Invested Hours"),
    "hours_balance": ("Hours Balance",),
    "package_limit": ("Hours Package Limit",),
    "package_available": ("Available Hours Package", "Hours Consumed"),
    "risk": ("Risk",),
    "account_manager": ("Account Manager", "AM"),
}


def month_picker(selected: str | None, today: date) -> dict[str, Any]:
    """
    Datos del selector de mes: mes elegido, anos, nombres y limites.

    Args:
        selected: Mes AAAA-MM de la peticion; si falta o no es valido se usa
            el mes actual.
        today: Fecha local de hoy.

    Returns:
        El mes elegido, los anos y meses a mostrar y los limites AAAA-MM.
    """
    last = today.replace(day=1)
    try:
        chosen = resolve_month(selected, today)
    except ValueError:
        chosen = last
    return {
        "value": chosen.strftime("%Y-%m"),
        "year": chosen.year,
        "month": chosen.month,
        "years": list(
            range(
                min(FIRST_MONTH.year, chosen.year),
                max(last.year, chosen.year) + 1,
            )
        ),
        "months": [
            {"num": number, "name": name}
            for number, name in enumerate(MONTH_NAMES, start=1)
        ],
        "min": FIRST_MONTH.strftime("%Y-%m"),
        "max": last.strftime("%Y-%m"),
    }


def snapshot_key(month: str | None = None) -> str:
    """Identifica el corte diario, compartido por detalle y Operativa."""
    day = timezone.localdate()
    return (
        "portal:eva4:snapshot:v10:"
        + day.isoformat()
        + ":"
        + resolve_month(month, day).strftime("%Y-%m")
    )


def cached_eva4(month: str | None = None) -> dict[str, Any]:
    """Obtiene el ultimo corte sin consultar Sheets."""
    if operational_results.enabled():
        chosen = resolve_month(month, timezone.localdate()).strftime("%Y-%m")
        return operational_results.read("eva4", {"month": chosen}) or {
            "available": False,
            "month": chosen,
            "error": f"EVA-04 pendiente de preparar para {chosen}.",
        }
    return cache.get(snapshot_key(month)) or {"available": False}


def build_eva4(values: list[list[Any]], today: date) -> dict[str, Any]:
    """Construye tres tablas conservando las cifras y fechas de ROC."""
    header = next(
        (
            i
            for i, row in enumerate(values[:20])
            if "client" in [norm(c) for c in row]
            and "status roc" in [norm(c) for c in row]
        ),
        None,
    )
    if header is None:
        raise ValueError("ROC no tiene encabezados Client y Status ROC.")
    headers = [norm(cell) for cell in values[header]]
    columns = {
        field: next(
            (
                headers.index(norm(alias))
                for alias in aliases
                if norm(alias) in headers
            ),
            -1,
        )
        for field, aliases in FIELDS.items()
    }
    processes = []
    for row in values[header + 1 :]:
        item: dict[str, Any] = {
            field: row[col] if 0 <= col < len(row) else ""
            for field, col in columns.items()
        }
        # Preserve source names, removing only accidental spacing. Do not
        # guess a manager for blank rows or merge processes sharing a BOT ID.
        for field in (
            "manager",
            "country",
            "client",
            "process",
            "account_manager",
        ):
            item[field] = " ".join(str(item[field] or "").split())
        status = norm(item["status"])
        if status not in {"activo", "active", "suspendido", "suspended"}:
            continue
        client = str(item["client"]).strip()
        if not client or norm(client) in {"total", "grand total"}:
            continue
        item["client"] = client
        item["status_code"] = (
            "active" if status in {"activo", "active"} else "suspended"
        )
        service = norm(item["service"]).upper()
        if service == "AER":
            continue
        item["service"] = LABELS.get(service, service)
        for field in ("start", "finish"):
            moment = to_datetime(item[field])
            item[field] = moment.date() if moment else None
        processes.append(item)
    missing = [
        FIELDS[name][0]
        for name in (
            "average_limit",
            "invested_hours",
            "hours_balance",
            "package_limit",
            "package_available",
        )
        if columns[name] < 0
    ]
    return {
        "available": True,
        "error": "",
        "loaded_at": timezone.localtime(),
        "processes": processes,
        **summarize(processes, today),
        "missing_columns": missing,
    }


# norm() deja la clave del servicio («T M»); en pantalla se muestra el nombre.
_SERVICE_KEYS = {label: key for key, label in LABELS.items()}


def summarize(processes: list[dict[str, Any]], today: date) -> dict[str, Any]:
    """Cuenta clientes, servicios y renovaciones de los procesos dados."""
    clients: dict[str, dict[str, Any]] = {}
    renewals: dict[tuple[Any, ...], dict[str, Any]] = {}
    service_totals: Counter[str] = Counter()
    statuses: Counter[str] = Counter()
    for item in processes:
        service = _SERVICE_KEYS.get(item["service"], item["service"])
        group = clients.setdefault(
            item["client"],
            {
                "name": item["client"],
                "services": Counter(),
                "active": 0,
                "suspended": 0,
                "total": 0,
            },
        )
        group["services"][service] += 1
        group[item["status_code"]] += 1
        group["total"] += 1
        service_totals[service] += 1
        statuses[item["status_code"]] += 1
        if item["finish"] is not None and item["project_id"]:
            due = (item["finish"] - today).days
            if due <= 90:
                identity = tuple(
                    item[field]
                    for field in (
                        "project_id",
                        "country",
                        "finish",
                        "manager",
                        "account_manager",
                    )
                )
                renewals[identity] = {
                    **item,
                    "due": due,
                    "urgency": "critical"
                    if due <= 30
                    else "warning"
                    if due <= 60
                    else "ok",
                }
    services = [*SERVICES, *sorted(set(service_totals) - set(SERVICES))]
    summary = sorted(
        clients.values(), key=lambda c: (-c["total"], c["name"].casefold())
    )
    for group in summary:
        group["counts"] = [group["services"][name] for name in services]
        del group["services"]
    return {
        "services": [LABELS.get(name, name) for name in services],
        "clients": summary,
        "service_totals": [service_totals[name] for name in services],
        "total": len(processes),
        "active": statuses["active"],
        "suspended": statuses["suspended"],
        # La tabla de procesos solo muestra los que estan en estado Activo.
        "active_processes": [
            p for p in processes if p["status_code"] == "active"
        ],
        "renewals": sorted(
            renewals.values(), key=lambda r: (r["due"], str(r["project_id"]))
        ),
        "renewal_count": len(renewals),
    }


def restrict(
    report: dict[str, Any], scope: AccessScope, today: date
) -> dict[str, Any]:
    """Deja solo los procesos del alcance y recalcula cada total y conteo.

    Se filtra antes de contar: los totales, las renovaciones y los clientes
    de quien tiene un alcance limitado nunca incluyen datos ajenos.
    """
    if scope.unrestricted or not report.get("available"):
        return report
    kept = [
        p
        for p in report["processes"]
        if scope.allows_project(p["project_id"], p["client"])
    ]
    return {
        **report,
        "processes": kept,
        **summarize(kept, today),
        "unmatched_tasks": sum(p.get("invested_hours") is None for p in kept),
        "missing_limits": sum(
            p.get("average_limit") in (None, "") for p in kept
        ),
    }


def clockify_project_map(
    reader: Any, report: dict[str, Any], year: int
) -> dict[str, str]:
    """
    ROC ID -> nombre del proyecto de Clockify cuando no se llaman igual.

    Usa la misma resolucion que el resto del portal: primero el vinculo manual
    de la hoja Clockify_Vinculos, luego el nombre exacto y, al final, un unico
    nombre que contenga el ID. Sin la base de datos de horas no hay IDs de
    Clockify que enlazar y se usa el ROC ID tal cual.

    Args:
        reader: Repositorio de Sheets.
        report: Resultado de build_eva4.
        year: Ano de las horas.

    Returns:
        task_key(ROC ID) -> task_key(nombre del proyecto en Clockify).
    """
    if not use_store(year):
        return {}
    from apps.clockify.services.project_matcher import (
        resolve_clockify_project,
    )
    from apps.clockify.services.time_entry_loader import load_project_links
    from apps.datastore.services.stored_base import clockify_projects

    try:
        links = load_project_links(reader)
    except DashboardError:
        links = {}
    projects = clockify_projects(year)
    mapping: dict[str, str] = {}
    for roc_id in {str(p["project_id"]).strip() for p in report["processes"]}:
        if not roc_id:
            continue
        found = resolve_clockify_project(roc_id, projects, links)
        if found is not None:
            mapping[task_key(roc_id)] = task_key(found.name)
    return mapping


def load_eva4(month: str | None = None) -> dict[str, Any]:
    """Actualiza el corte desde Sheets y conserva el anterior si falla."""
    try:
        resolve_month(month, timezone.localdate())
    except ValueError as error:
        return {"available": False, "error": str(error)}
    if operational_results.enabled():
        return cached_eva4(month)
    key = snapshot_key(month)
    previous = cached_eva4(month)
    if previous["available"] and cache.get(key + ":fresh"):
        return previous
    try:
        result = _calculate_eva4(month)
    except (DashboardError, ValueError) as error:
        return {**previous, "error": str(error)}
    cache.set(key, result, 86400)
    cache.set(key + ":fresh", True, 300)
    return result


def _calculate_eva4(month: str | None = None) -> dict[str, Any]:
    """Original EVA 4 calculation, shared by the local preparation job."""
    selected_month = resolve_month(month, timezone.localdate())
    reader = (
        operational_results.reader()
        if operational_results.enabled()
        else build_sheet_repository()
    )
    result = build_eva4(reader.read_values("ROC"), timezone.localdate())
    source = f"08.Base Clockify {selected_month.year}"
    candidates = (
        "EVA-04 Report",
        f"ROC | Desgloce por Bot {selected_month.year}",
    )
    if operational_results.enabled():
        names = operational_results.reader().rows.get("__sheet_ids__", {})
        for name in candidates:
            if name in names and not reader.sheet_exists(name):
                raise ValueError(f"Falta sincronizar la hoja {name}.")
    limits = [name for name in candidates if reader.sheet_exists(name)]
    reader.prefetch(limits)
    for name in limits:
        apply_limits(result, reader.read_values(name))
    index = load_hour_index(reader, selected_month.year)
    enrich_hours(
        result,
        [],
        selected_month,
        index=index,
        project_map=clockify_project_map(reader, result, selected_month.year),
    )
    result["hours_source"] = source
    result["hours_origin"] = (
        "database" if use_store(selected_month.year) else "sheet"
    )
    result["current_month"] = timezone.localdate().strftime("%Y-%m")
    result["missing_columns"] = []
    result["limit_sources"] = ", ".join(["ROC", *limits])
    return result

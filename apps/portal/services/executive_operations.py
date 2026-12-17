"""Budget, avance y ETC de proyectos con actividad en 2026."""

import hashlib
import threading
from datetime import date
from typing import Any

from django.core.cache import cache
from django.utils import timezone

from apps.clockify.provider import build_clockify_loader
from apps.clockify.services.cr_hours import canonical_cr_id
from apps.ejecutivo.services.ixb_rules import calculate_exact_burn
from apps.portal.services import operational_results
from apps.portal.services.executive_period import bounds, cache_suffix
from apps.portal.services.executive_population import population
from core.sheets.factory import build_sheet_repository
from core.time_entries.investment import investment_categories
from core.utils.source_refresh import force_sources

_WARM_LOCK = threading.Lock()

TERMINAL = {
    "completed",
    "completado",
    "finalizado",
    "finished",
    "cancelled",
    "canceled",
    "cancelado",
}


def burn_key(project: dict[str, Any]) -> str:
    """Cache por ID exacto y periodo de ejecucion."""
    return (
        "portal:executive-operations:burn:v5:"
        + cache_suffix()
        + hashlib.sha256(
            str(
                (project["id"].casefold(), project["start"], project["end"])
            ).encode()
        ).hexdigest()
    )


def calculate_burn(pid: str) -> dict[str, Any]:
    """Lee el consumo con el cargador y las reglas CR existentes."""
    project = next(
        (
            p
            for p in population()
            if p["id"].casefold() == pid.strip().casefold()
        ),
        None,
    )
    if project is None:
        raise ValueError("Proyecto fuera de la poblacion de 2026")
    return _project_burn(project)


def _project_burn(project: dict[str, Any]) -> dict[str, Any]:
    """Calcula el consumo de un proyecto ya resuelto en la poblacion."""
    durable = operational_results.enabled()
    result = (
        operational_results.burn(project)
        if durable
        else cache.get(burn_key(project))
    )
    if result is not None and not force_sources.get():
        return result
    reader = (
        operational_results.reader() if durable else build_sheet_repository()
    )
    loader = (
        operational_results.loader()
        if durable
        else build_clockify_loader(reader)
    )
    entries = loader.load_project(
        project["id"],
        (
            date.fromisoformat(project["start"]),
            date.fromisoformat(project["end"]),
        ),
        **(
            {"authoritative_range": True}
            if project.get("source") == "Azure DevOps"
            else {}
        ),
    )
    burn = (
        calculate_exact_burn(entries, canonical_cr_id(project["id"]))
        if project["service"] in {"IXB", "RAAS", "SAAS"}
        else round(
            sum({e.entry_id: e.duration_hours for e in entries}.values()), 2
        )
    )
    metric_entries = {}
    first, last = bounds()
    for e in entries:
        day = e.started_at.date() if e.started_at else None
        if day is not None and not first <= day <= last:
            continue
        identity = e.entry_id or str(
            (e.resource_name, e.started_at, e.duration_hours, e.task_name)
        )
        metric_entries[identity] = {
            "hours": e.duration_hours,
            "billable": e.is_billable,
            "operational": "operational" in investment_categories(e.tags),
            "commercial": "commercial" in investment_categories(e.tags),
        }
    result = {
        "id": project["id"],
        "burn": burn,
        "metric_entries": metric_entries,
    }
    if durable:
        state = operational_results.draft()
        if state is not None:
            state.burns[project["id"].casefold()] = result
    else:
        cache.set(
            burn_key(project),
            result,
            86400
            if project["end"] < timezone.localdate().isoformat()
            else 21600,
        )
    return result


def global_facturability(
    prepare: bool = False, *, metrics: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Horas facturables / capacidad del mismo corte de Capacidad instalada."""
    data = (
        installed_capacity_metrics(prepare=prepare)
        if metrics is None
        else metrics
    )
    capacity = data["facturability_capacity"]
    billable = data["capacity_billable_hours"]
    pending = data["facturability_pending_months"]
    return {
        "facturability": round(billable / capacity * 100, 2)
        if capacity and not pending
        else None,
        "facturability_source": "installed_capacity_period_v3",
        "facturability_period": data["facturability_period"],
        "facturability_cutoff": data["facturability_cutoff"],
        "facturability_pending_months": pending,
        "facturability_partial": data["facturability_partial"],
        "facturability_billable_hours": billable,
        "facturability_capacity": capacity,
    }


def installed_capacity_metrics(prepare: bool = False) -> dict[str, Any]:
    """Global consumed hours / team capacity for the selected period."""
    from apps.portal.services.capacity_range import range_month

    first, last = bounds()
    today = timezone.localdate()
    cutoff = min(last, today)
    months = [
        f"{i // 12:04d}-{i % 12 + 1:02d}"
        for i in range(
            first.year * 12 + first.month - 1,
            last.year * 12 + last.month,
        )
    ]
    capacity = consumed = billable = 0.0
    pending = []
    estimated = False
    for month in months:
        item = range_month(month, first, last, prepare=prepare)
        if not item or item.get("error"):
            pending.append(month)
            continue
        if item.get("partial"):
            pending.append(month)
        capacity += item["base"]
        consumed += item["consumed"]
        billable += item["billable"]
        estimated = estimated or item["estimated"]
    return {
        "facturability": round(consumed / capacity * 100, 2)
        if capacity
        else None,
        "facturability_source": "team_capacity_date_range_v2",
        "facturability_period": f"{first:%d/%m/%Y} – {last:%d/%m/%Y}",
        "facturability_cutoff": cutoff.isoformat(),
        "facturability_pending_months": pending,
        "facturability_partial": bool(pending or last > today or estimated),
        "capacity_estimated": estimated,
        "capacity_billable_hours": round(billable, 2),
        "facturability_consumed_hours": round(consumed, 2),
        "facturability_capacity": round(capacity, 2),
    }


def operations_summary() -> dict[str, Any]:
    """Compone presupuesto, avance y ETC desde consumos preparados."""
    durable = operational_results.enabled()
    if durable and operational_results.draft() is None:
        saved = operational_results.summary()
        if saved is not None:
            return saved
    projects = population()
    budget = 0
    burn = 0
    paired_budget = 0
    pending: list[str] = []
    known = 0
    missing_budget = 0
    missing_budget_ids = []
    consumption_projects = 0
    metric_entries = {}
    for project in projects:
        planned = project["budget"]
        if planned is None:
            missing_budget += 1
            missing_budget_ids.append(project["id"])
        else:
            budget += planned
        consumption = (
            operational_results.burn(project)
            if durable
            else cache.get(burn_key(project))
        )
        if consumption is None:
            pending.append(project["id"])
        else:
            consumption_projects += 1
            metric_entries.update(consumption.get("metric_entries", {}))
        if consumption is not None and planned is not None:
            known += 1
            paired_budget += planned
            burn += consumption["burn"]
    total_hours = sum(e["hours"] for e in metric_entries.values())
    billable_hours = sum(
        e["hours"] for e in metric_entries.values() if e["billable"]
    )
    months = max(
        1,
        (bounds()[1].year - bounds()[0].year) * 12
        + bounds()[1].month
        - bounds()[0].month
        + 1,
    )
    result = {
        "facturability": round(billable_hours / total_hours * 100, 2)
        if total_hours and not pending
        else None,
        "investment_operational": round(
            sum(
                e["hours"] for e in metric_entries.values() if e["operational"]
            ),
            2,
        )
        if consumption_projects
        else None,
        "investment_commercial": round(
            sum(
                e["hours"]
                for e in metric_entries.values()
                if e.get("commercial")
            ),
            2,
        )
        if consumption_projects
        else None,
        "fte": round((paired_budget - burn) / months / 360, 2)
        if known and not pending
        else None,
        "fte_months": months,
        "budget": round(budget, 2),
        "burn": round(burn, 2),
        "advance": round(burn / paired_budget * 100, 2)
        if paired_budget
        else None,
        "etc": round(paired_budget - burn, 2) if known else None,
        "projects": len(projects),
        "known_projects": known,
        "pending_ids": pending,
        "missing_budget": missing_budget,
        "missing_budget_ids": missing_budget_ids,
        "consumption_projects": consumption_projects,
        "investment_partial": bool(pending),
        "partial": bool(pending or missing_budget),
        "year": bounds()[0].year,
    }
    capacity_metrics = installed_capacity_metrics()
    base = capacity_metrics["facturability_capacity"]
    consumed = capacity_metrics["facturability_consumed_hours"]
    available = not capacity_metrics["facturability_pending_months"]
    result.update(
        advance=capacity_metrics["facturability"] if available else None,
        etc=round(base - consumed, 2) if available else None,
        capacity_base=base if available else None,
        capacity_consumed_hours=consumed if available else None,
        capacity_partial=capacity_metrics["facturability_partial"],
        capacity_estimated=capacity_metrics.get("capacity_estimated", False),
        capacity_cutoff=capacity_metrics.get("facturability_cutoff"),
        capacity_pending_months=capacity_metrics[
            "facturability_pending_months"
        ],
        fte=None,
    )
    result.update(global_facturability(metrics=capacity_metrics))
    result["partial"] = bool(
        result["partial"] or capacity_metrics["facturability_pending_months"]
    )
    if not durable and not result["partial"]:
        cache.set(operations_snapshot_key(), result, 86400)
        cache.set(operations_snapshot_key() + ":fresh", True, 300)
    return result


def warm_operations(only_stale: bool = False) -> dict[str, Any]:
    """Prepara el componente ejecutivo con dos consultas simultaneas."""
    if operational_results.enabled():
        return operational_results.prepare(only_stale=only_stale)
    with _WARM_LOCK:
        if only_stale and cache.get(operations_snapshot_key() + ":fresh"):
            return {"ok": True, "error": ""}
        return _prepare_operations()


def _prepare_operations() -> dict[str, Any]:
    """Prepara consumos y conserva el ultimo resumen disponible."""
    from core.exceptions import DashboardError
    from core.utils.parallel import map_in_parallel

    def prepare(project: dict[str, Any]) -> str:
        try:
            _project_burn(project)
        except (DashboardError, ValueError) as error:
            return str(project["id"]) + ": " + str(error)
        return ""

    outcomes = (
        map(prepare, population())
        if operational_results.enabled()
        else map_in_parallel(prepare, population(), max_workers=2)
    )
    failures = [e for e in outcomes if e]
    installed_capacity_metrics(prepare=True)
    summary = operations_summary()
    if operational_results.enabled():
        state = operational_results.draft()
        operational_results.stage(
            "executive",
            {},
            {
                "summary": summary,
                "population": population(),
                "burns": state.burns if state else {},
            },
            complete=not summary["partial"],
        )
        operational_results.stage(
            "executive_summary", {}, summary, complete=not summary["partial"]
        )
        return {"ok": not failures, "error": "; ".join(failures)}
    previous = cached_operations_snapshot()
    if not summary["partial"] or not previous or previous.get("partial"):
        cache.set(operations_snapshot_key(), summary, 86400)
        cache.set(operations_snapshot_key() + ":fresh", True, 300)
    return {"ok": not failures, "error": "; ".join(failures)}


def operations_snapshot_key() -> str:
    """Clave del ultimo resumen ejecutivo preparado del dia."""
    return (
        "portal:executive-operations:snapshot:v16:"
        + timezone.localdate().isoformat()
        + cache_suffix()
    )


def cached_operations_snapshot() -> dict[str, Any]:
    """Devuelve el corte preparado sin leer Sheets ni Clockify."""
    if operational_results.enabled():
        return operational_results.summary() or {}
    saved = cache.get(operations_snapshot_key()) or {}
    if (
        saved
        and saved.get("facturability_source") != "installed_capacity_period_v3"
    ):
        saved = {**saved, **global_facturability()}
    return saved

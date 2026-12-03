"""Calendario vigente de IXB/RaaS por iteraciones exactas de Azure."""

from datetime import date, datetime

from apps.azure_devops.services.project_resolver import resolve_azure_project
from apps.ejecutivo.services.azure_stages import (
    build_stage_range,
    infer_sprint,
    path_matches_sprint,
    stage_from_path,
)
from apps.ejecutivo.services.ixb_summary import list_azure_projects
from core.exceptions import DashboardError
from core.utils.dates import to_datetime


def load_current_schedule(azure, project_id: str, now: datetime) -> dict:
    """Usa el sprint exacto; el fin del calendario no prueba el cierre."""
    result = {"source": "Azure Iterations", "available": False, "stages": []}
    if azure is None:
        return result
    try:
        name = resolve_azure_project(project_id, list_azure_projects(azure))
        sprint = infer_sprint(project_id)
        iterations = [
            row
            for row in azure.list_iterations(name)
            if path_matches_sprint(str(row.get("path") or ""), sprint)
            and stage_from_path(str(row.get("path") or ""))
        ]
    except DashboardError:
        return result
    iterations = [
        {
            **row,
            "fechaInicio": _day(row.get("fechaInicio")),
            "fechaFin": _day(row.get("fechaFin")),
        }
        for row in iterations
    ]
    schedule = build_stage_range(name, iterations, [sprint], now.date())
    stages = [
        {
            "name": stage_from_path(str(row.get("path") or "")),
            "path": row.get("path"),
            "start": _day(row.get("fechaInicio")),
            "finish": _day(row.get("fechaFin")),
        }
        for row in iterations
    ]
    return {
        **result,
        "available": bool(schedule.start and schedule.finish),
        "project": name,
        "sprint": sprint,
        "start": _day(schedule.start),
        "finish": _day(schedule.finish),
        "current_stage": schedule.current_stage if iterations else "",
        "stages": stages,
    }


def _day(value) -> str:
    """Azure iteration dates are calendar dates, without timezone shifting."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raw = str(value or "")
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        parsed = to_datetime(value)
        return parsed.date().isoformat() if parsed else ""


def schedule_milestones(schedule, counts, now):
    """Fechas vigentes y estado por evidencia WI, no por vencer una fecha."""
    result = []
    for index, stage in enumerate(schedule.get("stages") or [], 1):
        closed, total = counts.get(stage["name"].lower(), (0, 0))
        completed = total > 0 and closed == total
        started = bool(
            stage.get("start") and stage["start"] <= now.date().isoformat()
        )
        result.append(
            {
                "orden": index,
                "nombre": stage["name"],
                "fechaInicioPlan": stage.get("start") or "",
                "fechaFinPlan": stage.get("finish") or "",
                "fechaInicioReal": "",
                "fechaFinReal": "",
                "estado": "Completado"
                if completed
                else "En curso"
                if started
                else "Pendiente",
            }
        )
    return result

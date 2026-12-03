"""Matriz diaria completa de una persona, sin cambiar los KPIs mensuales."""

import calendar
from datetime import date

from apps.capacidad.services.team_capacity import build_team_capacity
from apps.gse.services.cells import norm
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository


def matrix_detail(month, person, records):
    """Mismos metadatos de Capacidad; horas originales, Billable o no."""
    metadata = {}
    try:
        team = build_team_capacity(build_sheet_repository(), month)
        metadata = {
            norm(row["idProyecto"]): row
            for row in team["filas"]
            if norm(row["nombre"]) == norm(person)
        }
    except DashboardError:
        pass
    grouped = {}
    for entry in records:
        key = (entry["project_id"], entry["project"], entry["billable"])
        if key not in grouped:
            meta = metadata.get(norm(entry["project"]), {})
            grouped[key] = {
                "nombre": person,
                "rol": meta.get("rol", ""),
                "banda": meta.get("banda", ""),
                "dm": meta.get("dm", ""),
                "idProyecto": entry["project"],
                "proyecto": meta.get("proyecto") or entry["project"],
                "inicio": meta.get("inicio") or entry["date"],
                "fin": meta.get("fin") or entry["date"],
                "concepto": meta.get("concepto", ""),
                "facturable": "Facturable"
                if entry["billable"]
                else "No facturable",
                "cargabilidad": meta.get("cargabilidad", ""),
                "capacidad": meta.get("capacidad", ""),
                "total": 0,
                "daily": {},
            }
        row = grouped[key]
        meta = metadata.get(norm(entry["project"]), {})
        if not meta.get("inicio"):
            row["inicio"] = min(row["inicio"], entry["date"])
        if not meta.get("fin"):
            row["fin"] = max(row["fin"], entry["date"])
        row["total"] += entry["hours"]
        row["daily"][entry["date"]] = (
            row["daily"].get(entry["date"], 0) + entry["hours"]
        )
    first = date.fromisoformat(month + "-01")
    days = [
        f"{month}-{day:02d}"
        for day in range(1, calendar.monthrange(first.year, first.month)[1] + 1)
    ]
    return {
        "matrix": list(grouped.values()),
        "days": days,
        "billable": round(sum(r["hours"] for r in records if r["billable"]), 2),
        "nonbillable": round(
            sum(r["hours"] for r in records if not r["billable"]), 2
        ),
    }

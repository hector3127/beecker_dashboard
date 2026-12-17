"""Operativa uses the exact EVA populations and legacy capacity RPCs."""

import calendar
import hashlib
import json
import re
import unicodedata
from datetime import date
from typing import Any

from django.core.cache import cache
from django.utils import timezone

from apps.capacidad.services.team_capacity import build_team_capacity
from apps.clockify.provider import build_clockify_loader
from apps.portal.constants import CLOCKIFY_EXCLUDED_PROJECTS
from apps.portal.schemas import ProjectView
from apps.portal.services import operational_results
from core.exceptions import DashboardError, describe_error
from core.sheets.factory import build_sheet_repository
from core.time_entries.investment import investment_categories


def norm(value: Any) -> Any:
    """Normaliza nombres para cruzar fuentes operativas."""
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", str(value or "").lower())
        if not unicodedata.combining(c)
    ).strip()


def remaining_days(project: Any) -> Any:
    """Calcula los dias restantes hasta terminar el proyecto."""
    from datetime import datetime

    for pattern in ("%d/%m/%y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return (
                datetime.strptime(str(project.end), pattern).date()
                - timezone.localdate()
            ).days
        except ValueError:
            pass
    return getattr(project, "renewal_days", None)


def aer_open_risks(project_ids: Any) -> Any:
    # Lee riesgos del dashboard sin ejecutar la limpieza de escrituras.
    """Cuenta riesgos abiertos sin modificar las hojas."""
    if not project_ids:
        return {}
    from apps.aer.constants import SHEET_RISKS
    from apps.aer.services.plan import is_closed
    from apps.aer.services.risks_actions import dedup_risks

    key = "portal:aer-open-risks:v1"
    durable = operational_results.enabled()
    rows = None if durable else cache.get(key)
    if rows is None:
        try:
            reader = (
                operational_results.reader()
                if durable
                else build_sheet_repository()
            )
            if durable and reader.rows.get("__aer_manual_pending__", {}).get(
                "AER_Riesgos"
            ):
                raise DashboardError("Riesgos AER pendientes de sincronizar.")
            rows = (
                reader.read_as_objects(SHEET_RISKS)
                if reader.sheet_exists(SHEET_RISKS)
                else []
            )
            if not durable:
                cache.set(key, rows, 300)
        except DashboardError:
            return {pid: "No disponible" for pid in project_ids}
    return {
        pid: sum(
            1
            for row in dedup_risks(
                [
                    row
                    for row in rows
                    if str(row.get("ID_Proyecto") or "").strip() == pid
                ]
            )
            if not is_closed(row.get("Estado") or "Abierto")
            and row.get("Riesgo")
        )
        for pid in project_ids
    }


def eva_projects(ixb: Any, aer: Any) -> Any:
    """Convierte proyectos EVA a la poblacion operativa."""
    result = []
    for p in [*ixb.view.projects, *aer.view.projects]:
        paused = getattr(p, "status_code", "") == "sus"
        days = remaining_days(p)
        progress = p.progress
        over_hours = p.budget > 0 and p.burn is not None and p.burn > p.budget
        few_hours = (
            p.budget > 0
            and p.burn is not None
            and p.budget - p.burn <= p.budget * 0.10
        )
        health = (
            "Cr\u00edtica"
            if over_hours or (days is not None and days < 0)
            else "En Riesgo"
            if days is None or (days <= 30 and few_hours)
            else "A tiempo"
        )
        result.append(
            ProjectView(
                p.project_id,
                p.name,
                getattr(p, "client", ""),
                p.manager,
                p.service,
                "En Pausa" if paused else "Activo",
                health,
                "",
                round(progress or 0),
                days or 0,
                p.budget,
                p.burn or 0,
                p.etc or 0,
                health_reason=(
                    " ".join(
                        (
                            ["Consumo superior al presupuesto en horas."]
                            if over_hours
                            else []
                        )
                        + (
                            [
                                "Fecha de fin o renovación vencida "
                                f"hace {-days} días."
                            ]
                            if days is not None and days < 0
                            else []
                        )
                    )
                    if health == "Crítica"
                    else "Falta fecha de fin o renovación."
                    if health == "En Riesgo" and days is None
                    else (
                        f"Quedan {days} días y como máximo "
                        "el 10% del presupuesto en horas."
                    )
                    if health == "En Riesgo"
                    else ""
                ),
                fte=renewal_fte(p),
                finish=getattr(p, "end", ""),
                renewal_days=days,
            )
        )
    return result


def renewal_fte(project: Any) -> float | None:
    """AER conserva su FTE; T&M usa horas restantes redondeadas / 168."""
    from apps.portal.services.tym_fte import remaining_fte

    if project.service.upper() not in {"T&M", "TYM"}:
        return getattr(project, "fte", None)
    return remaining_fte(project.etc, getattr(project, "end", ""))


def tagged_investment(
    projects: Any,
    include_suspended: Any = False,
    date_range: tuple[date, date] | None = None,
) -> dict[str, Any]:
    """Suma inversion por etiquetas sin duplicar registros."""
    selected = {
        p.project_id: p
        for p in projects
        if p.project_id not in CLOCKIFY_EXCLUDED_PROJECTS
        and (include_suspended or getattr(p, "status_code", "") != "sus")
    }
    ids = sorted(selected)
    signature = hashlib.sha256(
        json.dumps(
            [
                (
                    pid,
                    str(getattr(selected[pid], "start", "")),
                    str(getattr(selected[pid], "end", "")),
                )
                for pid in ids
            ],
            ensure_ascii=True,
        ).encode("utf-8")
        + str(date_range).encode("ascii")
    ).hexdigest()
    key = (
        "portal:tagged-investment:v13:"
        + timezone.localdate().isoformat()
        + ":"
        + signature
    )
    from apps.portal.services.operational_details import selection_parameters

    durable = operational_results.enabled()
    parameters = (
        selection_parameters(
            selected.values(),
            suspended=bool(include_suspended),
            date_range=date_range,
        )
        if durable
        else {}
    )
    stored = (
        operational_results.read("investment", parameters)
        if durable
        else cache.get(key)
    )
    if isinstance(stored, dict):
        return stored
    totals = {"operational": 0.0, "commercial": 0.0}
    by_project = {pid: {"operational": 0.0, "commercial": 0.0} for pid in ids}
    today = timezone.localdate()
    month_index = today.year * 12 + today.month - 1
    labels = (
        "Ene",
        "Feb",
        "Mar",
        "Abr",
        "May",
        "Jun",
        "Jul",
        "Ago",
        "Sep",
        "Oct",
        "Nov",
        "Dic",
    )
    monthly: dict[str, dict[str, Any]] = {}
    for offset in range(5, -1, -1):
        year, month = divmod(month_index - offset, 12)
        monthly[f"{year}-{month + 1:02d}"] = {
            "label": f"{labels[month]} {year}",
            "billable": 0.0,
            "operational": 0.0,
            "commercial": 0.0,
            "projects": {},
        }
    errors = []
    records = []
    seen = set()
    try:
        loader = (
            operational_results.loader(allow_unprepared=True)
            if durable
            else build_clockify_loader(build_sheet_repository())
        )
        for project_id in ids:
            try:
                project = selected[project_id]

                def parse_day(text: Any) -> Any:
                    from datetime import datetime

                    for pattern in ("%d/%m/%y", "%Y-%m-%d", "%d/%m/%Y"):
                        try:
                            return datetime.strptime(str(text), pattern).date()
                        except ValueError:
                            pass
                    return None

                start, end = (
                    parse_day(getattr(project, "start", "")),
                    parse_day(getattr(project, "end", "")),
                )
                if date_range:
                    start = max(start or date_range[0], date_range[0])
                    end = min(end or date_range[1], date_range[1])
                    if start > end:
                        continue
                entries = (
                    loader.load_project(project_id, (start, end))
                    if start and end
                    else loader.load_project(project_id)
                )
                suffix = re.search(r"_(S\d+|CR\d+)$", project_id, re.I)
                for entry in entries:
                    if suffix:
                        marker_text = " ".join(
                            [entry.task_name, entry.description, *entry.tags]
                        )
                        markers = re.findall(
                            r"(?<![A-Z0-9])(S\d+|CR\d+)(?![A-Z0-9])",
                            marker_text.upper(),
                        )
                        if markers and suffix[1].upper() not in markers:
                            continue
                    token = entry.entry_id or (
                        entry.project_id,
                        entry.resource_name,
                        entry.entry_date,
                        entry.duration_hours,
                        entry.description,
                    )
                    if token in seen:
                        continue
                    seen.add(token)
                    categories = investment_categories(entry.tags)
                    for category in categories:
                        totals[category] += entry.duration_hours
                        by_project[project_id][category] += entry.duration_hours
                        recorded = entry.entry_date
                        if (
                            recorded is not None
                            and hasattr(recorded, "tzinfo")
                            and timezone.is_aware(recorded)
                        ):
                            recorded = timezone.localtime(recorded)
                        recorded_day = (
                            recorded.date()
                            if recorded is not None
                            and hasattr(recorded, "date")
                            else recorded
                        )
                        records.append(
                            {
                                "entry_id": entry.entry_id,
                                "project": project_id,
                                "project_name": getattr(
                                    project, "name", project_id
                                ),
                                "resource": entry.resource_name,
                                "category": category,
                                "hours": entry.duration_hours,
                                "day": recorded_day.isoformat()
                                if recorded_day
                                else None,
                            }
                        )
                    recorded = entry.entry_date
                    if recorded is not None:
                        if hasattr(recorded, "tzinfo") and timezone.is_aware(
                            recorded
                        ):
                            recorded = timezone.localtime(recorded)
                        day = (
                            recorded.date()
                            if hasattr(recorded, "date")
                            else recorded
                        )
                        bucket = monthly.get(day.strftime("%Y-%m"))
                        if (
                            bucket is not None
                            and day <= today
                            and (not start or day >= start)
                            and (not end or day <= end)
                        ):
                            # Cada etiqueta cuenta en su propia categoría.
                            chart_categories = categories or (
                                ("billable",) if entry.is_billable else ()
                            )
                            for chart_category in chart_categories:
                                bucket[chart_category] += entry.duration_hours
                                item = bucket["projects"].setdefault(
                                    project_id,
                                    {
                                        "id": project_id,
                                        "name": project.name,
                                        "client": getattr(
                                            project, "client", ""
                                        ),
                                        "service": getattr(
                                            project, "service", ""
                                        ),
                                        "billable": 0.0,
                                        "operational": 0.0,
                                        "commercial": 0.0,
                                        "total": 0.0,
                                    },
                                )
                                item[chart_category] += entry.duration_hours
                                item["total"] += entry.duration_hours
            except DashboardError as error:
                errors.append(project_id + ": " + error.build_message())
    except DashboardError as error:
        errors.append(error.build_message())
    maximum = max(
        (
            sum(row[k] for k in ("billable", "operational", "commercial"))
            for row in monthly.values()
        ),
        default=0,
    )
    for row in monthly.values():
        row["projects"] = list(row["projects"].values())
        row["total"] = sum(
            row[k] for k in ("billable", "operational", "commercial")
        )
        for category in ("billable", "operational", "commercial"):
            row[category + "_height"] = (
                row[category] / maximum * 100 if maximum else 0
            )
    result = {
        "population": [
            {
                "project_id": pid,
                "client": getattr(selected[pid], "client", ""),
                "service": getattr(selected[pid], "service", ""),
                "manager": getattr(selected[pid], "manager", ""),
            }
            for pid in ids
        ],
        "records": records,
        "by_project": by_project,
        "monthly": list(monthly.values()),
        "monthly_has_data": maximum > 0,
        "totals": totals,
        "complete": not errors,
        "error": "; ".join(errors),
        "projects": len(ids),
    }
    if durable and operational_results.draft() is not None:
        operational_results.stage(
            "investment", parameters, result, complete=not errors
        )
    elif not durable and not errors:
        cache.set(key, result, 300)
    return result


def team_capacity_cache_key(month: str) -> str:
    """Clave compartida del resumen de capacidad instalado por mes."""
    result = "portal:team-capacity:v14:" + month
    from apps.portal.services.workforce_capacity import enabled, signature

    if enabled(month):
        result += (
            ":hr:"
            + hashlib.sha256(
                json.dumps(signature(), sort_keys=True).encode()
            ).hexdigest()
        )
    return result


def legacy_capacity(month: Any, *, cached_only: bool = False) -> Any:
    """Capacidad del equipo: Bandas/rol + Clockify (sin la hoja Recursos)."""
    key = team_capacity_cache_key(month)
    durable = operational_results.enabled()
    cached = (
        operational_results.read("capacity_summary", {"month": month})
        if durable
        else cache.get(key)
    )
    if cached is not None:
        return cached
    if cached_only:
        return None
    if durable and operational_results.draft() is None:
        return {"month": month, "error": "Capacidad pendiente de preparar."}
    try:
        team = (
            operational_results.read("capacity", {"month": month})
            if durable
            else None
        )
        if team is None:
            team = build_team_capacity(
                operational_results.reader()
                if durable
                else build_sheet_repository(),
                month,
            )
    except DashboardError as error:
        result = {"month": month, "error": describe_error(error)}
        if durable:
            operational_results.stage(
                "capacity_summary", {"month": month}, result, complete=False
            )
        else:
            cache.set(key, result, 60)
        return result
    from apps.portal.services.capacity_cutoff import cutoff_for
    from apps.portal.services.operations_live import (
        capacity_categories,
        report_day,
        team_at_report_day,
    )

    current = month == timezone.localdate().strftime("%Y-%m")
    if current:
        team = team_at_report_day(team)
    summary = team["resumen"]
    result = {
        "month": month,
        "categories": capacity_categories(team),
        "through": report_day(month).isoformat() if current else None,
        "cutoff": cutoff_for(month).isoformat()
        if current and cutoff_for(month)
        else None,
        "people": summary["personas"],
        "registered_people": summary["conHoras"],
        "days": team["diasHabiles"],
        "base": summary["base"],
        "consumed": summary["registradas"],
        "billable": summary["facturables"],
        "available": summary["saldo"],
        "over": summary["sobreJornada"],
        "pending": 0,
    }
    if team.get("clockify_month"):
        result.update(
            source="clockify",
            roster_source="Bandas/rol · Operaciones",
            recorded_people=summary["conHoras"],
            nonbillable=round(
                summary["registradas"] - summary["facturables"], 2
            ),
            projects=len(
                {
                    row["idProyecto"]
                    for row in team["filas"]
                    if row["idProyecto"]
                }
            ),
            workday_hours=team["jornada"],
            clockify_month=team["clockify_month"],
        )
    if team.get("workforce"):
        result.update(
            workforce=team["workforce"],
            roster_source="Planilla Máster · Operaciones",
            pending=len(team["workforce"]["pending"]),
        )
    if durable:
        operational_results.stage("capacity_summary", {"month": month}, result)
    else:
        cache.set(key, result, 300)
    return result


def manager_monthly_history(manager: Any, current_projects: Any) -> Any:
    """Incluye proyectos cerrados que se cruzan con los ultimos seis meses."""
    from types import SimpleNamespace

    from apps.clockify.services.date_ranges import ProjectDateRangeResolver
    from apps.ejecutivo.services.aer_tym_summary import (
        find_mpb_header,
        resolve_columns,
    )
    from apps.ejecutivo.services.ixb_rules import (
        find_delivery_manager,
        read_history_id,
        read_project_id,
        read_project_manager,
    )
    from apps.ejecutivo.services.mpb_values import (
        parse_mpb_date,
        parse_mpb_hours,
        read_cell,
    )
    from core.sheets import sheet_names
    from core.utils.text import get_flexible_value

    today = timezone.localdate()
    index = today.year * 12 + today.month - 6
    year, month = divmod(index, 12)
    first = date(year, month + 1, 1)
    manager_signature = hashlib.sha256(manager.encode("utf-8")).hexdigest()
    cache_key = (
        "portal:dm-monthly-history:v8:"
        + manager_signature
        + ":"
        + today.isoformat()
    )
    from apps.portal.services.operational_details import selection_parameters

    durable = operational_results.enabled()
    current_projects = list(current_projects)
    parameters = (
        {
            "manager": str(manager),
            **selection_parameters(current_projects),
        }
        if durable
        else {}
    )
    cached = (
        operational_results.read("manager_history", parameters)
        if durable
        else cache.get(cache_key)
    )
    if cached is not None:
        return cached
    try:
        reader = (
            operational_results.reader()
            if durable
            else build_sheet_repository()
        )
        rows = reader.read_as_objects(sheet_names.SHEET_PROJECTS)
        history = (
            reader.read_as_objects(sheet_names.SHEET_PROJECTS_HISTORY)
            if reader.sheet_exists(sheet_names.SHEET_PROJECTS_HISTORY)
            else []
        )
        candidates = {p.project_id: p for p in current_projects}
        resolver = ProjectDateRangeResolver(reader, today)
        references = {
            read_project_id(row): row for row in rows if read_project_id(row)
        }
        for row in history:
            pid = read_history_id(row)
            if not pid:
                continue
            merged = references.setdefault(pid, {"ID_Proyecto": pid})
            aliases = {
                "Nombre": ["Project Name", "Nombre"],
                "Cliente": ["Account", "Client", "Cliente"],
                "Servicio": ["Service", "Servicio"],
                "Budget_Hrs": ["Budget", "Budget_Hrs", "Presupuesto"],
                "Delivery Manager": ["Delivery Manager", "Delivery_Manager"],
            }
            for field, names in aliases.items():
                value = get_flexible_value(row, names)
                if value is not None and str(value).strip():
                    merged[field] = value
            if pid in candidates:
                current = candidates[pid]
                candidates[pid] = SimpleNamespace(
                    project_id=pid,
                    name=str(merged.get("Nombre") or current.name),
                    client=str(
                        merged.get("Cliente") or getattr(current, "client", "")
                    ),
                    service=str(
                        merged.get("Servicio")
                        or getattr(current, "service", "")
                    ),
                    budget=parse_mpb_hours(merged["Budget_Hrs"])
                    if merged.get("Budget_Hrs") is not None
                    else getattr(current, "budget", None),
                    start=current.start,
                    end=current.end,
                )
        for pid, row in references.items():
            dm = find_delivery_manager(
                history, [row], pid
            ) or read_project_manager(row)
            if norm(dm) != norm(manager) or pid in candidates:
                continue
            try:
                period = resolver.resolve(pid)
            except DashboardError:
                continue
            if (
                period.start_date
                and period.end_date
                and period.start_date <= today
                and period.end_date >= first
            ):
                candidates[pid] = SimpleNamespace(
                    project_id=pid,
                    name=str(row.get("Nombre") or pid),
                    client=str(row.get("Cliente") or ""),
                    service=str(
                        get_flexible_value(row, ["Servicio", "Service"]) or ""
                    ),
                    budget=parse_mpb_hours(row.get("Budget_Hrs")),
                    start=period.start_date.isoformat(),
                    end=period.end_date.isoformat(),
                )
        values = reader.read_values("MPB")
        header = find_mpb_header(values)
        if header is not None:
            columns = resolve_columns(values[header])
            for mpb_row in values[header + 1 :]:
                if norm(read_cell(mpb_row, columns["manager"])) != norm(
                    manager
                ):
                    continue
                pid = str(
                    read_cell(mpb_row, columns["project_id"]) or ""
                ).strip()
                mpb_start_text, mpb_end_text = (
                    parse_mpb_date(read_cell(mpb_row, columns["start"])),
                    parse_mpb_date(read_cell(mpb_row, columns["end"])),
                )
                mpb_start = (
                    date.fromisoformat(mpb_start_text)
                    if mpb_start_text
                    else None
                )
                mpb_end = (
                    date.fromisoformat(mpb_end_text) if mpb_end_text else None
                )
                if (
                    pid
                    and mpb_start
                    and mpb_end
                    and mpb_start <= today
                    and mpb_end >= first
                ):
                    candidates[pid] = SimpleNamespace(
                        project_id=pid,
                        name=str(read_cell(mpb_row, columns["name"]) or pid),
                        client=str(read_cell(mpb_row, columns["client"]) or ""),
                        service=str(
                            read_cell(mpb_row, columns["service"]) or ""
                        ),
                        budget=parse_mpb_hours(
                            read_cell(mpb_row, columns["budget"])
                        ),
                        start=mpb_start.isoformat(),
                        end=mpb_end.isoformat(),
                    )
        from copy import deepcopy
        from datetime import datetime

        candidates = {
            pid: project
            for pid, project in candidates.items()
            if pid not in CLOCKIFY_EXCLUDED_PROJECTS
        }
        result = deepcopy(
            tagged_investment(
                list(candidates.values()),
                include_suspended=True,
                date_range=(first, today),
            )
        )

        def day(value: Any) -> Any:
            for pattern in ("%Y-%m-%d", "%d/%m/%y", "%d/%m/%Y"):
                try:
                    return datetime.strptime(str(value), pattern).date()
                except ValueError:
                    pass
            return None

        for offset, bucket in enumerate(result["monthly"]):
            yy, mm = divmod(first.year * 12 + first.month - 1 + offset, 12)
            month_start = date(yy, mm + 1, 1)
            month_end = min(
                today, date(yy, mm + 1, calendar.monthrange(yy, mm + 1)[1])
            )
            budget = 0.0
            missing = 0
            projects = {p["id"]: p for p in bucket["projects"]}
            for pid, project in candidates.items():
                start, end = day(project.start), day(project.end)
                if (
                    not start
                    or not end
                    or start > end
                    or start > month_end
                    or end < month_start
                ):
                    continue
                hours = getattr(project, "budget", None)
                planned = (
                    None
                    if hours is None or hours <= 0
                    else hours
                    * ((min(end, month_end) - max(start, month_start)).days + 1)
                    / ((end - start).days + 1)
                )
                item = projects.setdefault(
                    pid,
                    {
                        "id": pid,
                        "name": project.name,
                        "client": getattr(project, "client", ""),
                        "service": getattr(project, "service", ""),
                        "billable": 0,
                        "operational": 0,
                        "commercial": 0,
                        "total": 0,
                    },
                )
                item["project_budget"] = hours
                item["budget"] = (
                    round(planned, 2) if planned is not None else None
                )
                if planned is None:
                    missing += 1
                else:
                    budget += planned
            bucket["projects"] = list(projects.values())
            bucket["budget"] = round(budget, 2)
            bucket["budget_missing"] = missing
        result["scope"] = (
            "Incluye proyectos actuales y cerrados con fechas dentro "
            "del periodo. DM segun asignacion disponible en las hojas."
        )
        if durable and operational_results.draft() is not None:
            operational_results.stage(
                "manager_history",
                parameters,
                result,
                complete=result["complete"],
            )
        elif not durable and result["complete"]:
            cache.set(cache_key, result, 300)
        return result
    except DashboardError as error:
        result = {"complete": False, "error": error.build_message()}
        if durable and operational_results.draft() is not None:
            operational_results.stage(
                "manager_history", parameters, result, complete=False
            )
        return result

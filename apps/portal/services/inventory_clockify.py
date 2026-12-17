"""Clockify extraction for the Summary inventory; exact scopes only."""

import calendar
import re
import time
from datetime import date
from typing import Any

from django.conf import settings

from apps.clockify.constants import REPORT_TIMEZONE
from apps.clockify.services.clockify_client import ClockifyClient
from apps.datastore.services.clockify_store import read_month_rows
from apps.portal.services.inventory_metrics_core import assign_hours
from core.exceptions import DashboardError

Json = dict[str, Any]
CLOCK_ID = re.compile(
    r"^([A-Z]{2,8}(?:\.[A-Z]{1,8})?\.\d+(?:_(?:S\d+|CR\d*(?:_S\d+)?))?)"
    r"(?=$|[^A-Z0-9._])",
    re.I,
)


def bind_project(row: Json, projects: list[Any]) -> bool:
    """Vincula sólo una identidad exacta y un rango válido; no suma horas."""
    wanted = row["business_base"] + (
        f"_{row['scope']}" if row["scope"] not in {"", "BASE"} else ""
    )
    exact = [
        p
        for p in projects
        if (m := CLOCK_ID.match(p.name.strip()))
        and m[1].upper()
        in {
            wanted,
            row["idProyecto"],
            f"{row['business_base']}_{row['summary_scope']}",
        }
    ]
    if not exact:
        exact = [
            p
            for p in projects
            if (m := CLOCK_ID.match(p.name.strip()))
            and m[1].upper() == row["business_base"]
        ]
    if (
        len(exact) != 1
        or not row["scope"]
        or not row["fechaInicio"]
        or not row["fechaFin"]
        or row["fechaInicio"] > row["fechaFin"]
    ):
        return False
    row["clockify_project_id"] = exact[0].project_id
    match = CLOCK_ID.match(exact[0].name.strip())
    row["clockify_dedicated_scope"] = bool(
        match and match[1].upper() != row["business_base"]
    )
    return True


def extract_hours(
    data: Json,
    projects: list[Any],
    workspace: str,
    synced: frozenset[date],
    cut: date,
    *,
    reader: Any = None,
) -> Json:
    """Persist exact billable evidence for inventory scopes and date ranges."""
    started = time.perf_counter()
    rows = [
        r
        for r in data["rows"]
        if (not r["fechaInicio"] or r["fechaInicio"] <= cut.isoformat())
    ]
    groups: dict[str, list[Json]] = {}
    for row in rows:
        if not bind_project(row, projects):
            row["source_issues"].append("clockify_mapping_or_range_pending")
            continue
        groups.setdefault(row["clockify_project_id"], []).append(row)
    requests, local_months = 0, 0
    evidence: dict[str, list[Json]] = {}
    failures = []
    local_fallbacks = []
    client = ClockifyClient(settings.CLOCKIFY_API_KEY)
    for provider, selected in groups.items():
        start = min(date.fromisoformat(r["fechaInicio"]) for r in selected)
        end = min(cut, max(date.fromisoformat(r["fechaFin"]) for r in selected))
        entries: list[Json] = []
        try:
            month = start.replace(day=1)
            while month <= end:
                finish = date(
                    month.year,
                    month.month,
                    calendar.monthrange(month.year, month.month)[1],
                )
                local = read_month_rows(provider, month, synced)
                if local is None:
                    try:
                        if reader is not None:
                            fetched, count = reader.fetch(
                                provider,
                                month,
                                max(start, month),
                                min(end, finish),
                                client,
                            )
                        else:
                            fetched, count = (
                                client.fetch_detailed_report_counted(
                                    workspace,
                                    provider,
                                    max(start, month),
                                    min(end, finish),
                                    REPORT_TIMEZONE,
                                )
                            )
                        requests += count
                        entries.extend(fetched)
                    except DashboardError:
                        # El reporte global puede autorizar horas aunque el
                        # detalle del proyecto responda 403. Sólo un mes
                        # sincronizado acredita un reporte completo.
                        stored = (
                            read_month_rows(provider, month)
                            if settings.CLOCKIFY_STORE_ENABLED
                            and workspace == settings.CLOCKIFY_WORKSPACE_ID
                            else None
                        )
                        if stored is None:
                            raise
                        entries.extend(stored)
                        local_months += 1
                        local_fallbacks.append(
                            {
                                "project_id": provider,
                                "month": month.isoformat(),
                            }
                        )
                else:
                    local_months += 1
                    entries.extend(local)
                month = finish.fromordinal(finish.toordinal() + 1)
            if any(
                e.get("taskId")
                and not e.get("taskName")
                and not (e.get("task") or {}).get("name")
                for e in entries
            ):
                tasks = {
                    str(t["id"]): str(t.get("name", ""))
                    for t in (
                        reader.tasks(provider, client)
                        if reader is not None
                        else client.list_project_tasks(workspace, provider)
                    )
                }
                for entry in entries:
                    if not entry.get("taskName"):
                        entry["taskName"] = tasks.get(
                            str(entry.get("taskId")), ""
                        )
            # Closed sibling scopes still prevent untagged hours being
            # attributed to an open scope with an overlapping date range.
            context = selected + [
                dict(r)
                for r in data["rows"]
                if r not in selected
                and r["scope"]
                and (
                    not all(s.get("clockify_dedicated_scope") for s in selected)
                )
            ]
            assign_hours(context, entries, cut)
            evidence[provider] = entries
        except DashboardError:
            failures.append(provider)
            for row in selected:
                row["source_issues"].append("clockify_extraction_failed")
    data.update(
        clockify_seconds=time.perf_counter() - started,
        clockify_requests=requests,
        local_months=local_months,
        clockify_evidence=evidence,
        clockify_failures=failures,
        clockify_local_fallbacks=local_fallbacks,
    )
    return data


def local_hours(
    provider: str, rows: list[Json], synced: frozenset[date], cut: date
) -> list[Json] | None:
    """Lee meses locales completos, sin peticiones ni sumas parciales."""
    if not rows or any(
        not r.get("fechaInicio") or not r.get("fechaFin") for r in rows
    ):
        return None
    start = min(date.fromisoformat(r["fechaInicio"]) for r in rows)
    end = min(cut, max(date.fromisoformat(r["fechaFin"]) for r in rows))
    month = start.replace(day=1)
    months = []
    while month <= end:
        months.append(month)
        month = date(month.year + (month.month == 12), month.month % 12 + 1, 1)
    if any(m not in synced for m in months):
        return None
    entries = []
    for month in months:
        stored = read_month_rows(provider, month, synced)
        if stored is None:
            return None
        entries.extend(stored)
    return entries

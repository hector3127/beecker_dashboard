"""Costos DataRevenue: Clockify × CrossMargen 2026, o banda si no figura."""

import calendar
import hashlib
import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from functools import cached_property
from typing import Any

from django.core.cache import cache
from django.utils import timezone

from apps.clockify.provider import build_clockify_loader
from apps.gse.services.roster import find_band_column, read_roster_sheet
from apps.portal.services import financial_results
from apps.portal.services.executive_period import bounds, cache_suffix, current
from apps.portal.services.financial_azure_dates import (
    azure_scopes,
    project_key,
    uses_sheet_dates,
)
from apps.portal.services.financial_sources import (
    financial_loader,
    local_read_scope,
)
from apps.portal.services.financial_sources import (
    financial_reader as build_sheet_repository,
)
from core.sheets.project_year import mpb_previous_year_ids
from core.sheets.protocols import SheetReader
from core.time_entries.resource_rates import normalize_band, read_rate_by_band
from core.utils.dates import to_datetime
from core.utils.source_refresh import force_sources
from core.utils.text import normalize_name

_prepared_costs: ContextVar[dict[str, Any] | None] = ContextVar(
    "prepared_financial_costs", default=None
)


@contextmanager
def prepared_cost_scope():
    """Keep one preparation coherent even if the file cache culls entries."""
    if _prepared_costs.get() is not None:
        yield
        return
    costs = {}
    inputs = None
    if financial_results.enabled() and financial_results.draft() is None:
        inputs = financial_results.identity()
        costs = {
            key(pid): value
            for pid, value in financial_results.read_costs().items()
        }
    token = _prepared_costs.set(costs)
    try:
        with local_read_scope():
            yield
        if inputs is not None and financial_results.identity() != inputs:
            raise ValueError(
                "Las fuentes cambiaron durante la consulta financiera."
            )
    finally:
        _prepared_costs.reset(token)


def remember_prepared_cost(pid: str, result: Any) -> None:
    """Worker contexts share this dictionary only during one preparation."""
    prepared = _prepared_costs.get()
    if prepared is not None:
        prepared[key(pid)] = result


@dataclass(frozen=True)
class CostContext:
    """Fuentes y mapas de tarifas compartidos por la precarga financiera."""

    reader: SheetReader
    ids: list[str]
    allowed_ids: frozenset[str]
    today: date
    rates: dict[str, float]
    bands: dict[str, tuple[Any, str]]
    crossmargin: dict[str, dict[int, float | None]] = field(
        default_factory=dict
    )
    monthly_bands: dict[tuple[str, int, int], tuple[Any, str]] = field(
        default_factory=dict
    )
    workforce: Any = None

    @cached_property
    def azure_ranges(self) -> list[dict[str, Any]]:
        """Share the published Azure cut across project cost calculations."""
        return azure_scopes()


def prepare_cost_context(
    reader: SheetReader | None = None,
    ids: list[str] | None = None,
) -> CostContext:
    """Prepara IDs, bandas y tarifas una vez antes de iniciar los hilos."""
    reader = reader or build_sheet_repository()
    ids = project_ids(reader) if ids is None else ids
    from apps.portal.services.workforce_capacity import enabled

    first, last = bounds()
    legacy = not enabled(first.strftime("%Y-%m"))
    reader.prefetch(
        [
            *(["Bandas/rol"] if legacy else []),
            "Master rates",
            "CrossMargen",
            "Proyectos",
            "Historico_Proyectos",
            "Recursos",
            "MPB",
            "Clockify_Vinculos",
        ]
    )
    today = timezone.localdate()
    rates = read_rate_by_band(reader.read_values("Master rates"))
    from apps.portal.services.crossmargin_rates import read_crossmargin_rates

    crossmargin = read_crossmargin_rates(
        reader.read_values("CrossMargen")
        if reader.sheet_exists("CrossMargen")
        else []
    )
    bands = {}
    monthly_bands = {}
    from django.conf import settings

    from apps.portal.services.workforce_financial_bands import (
        WorkforceFinancialBands,
    )

    workforce = (
        WorkforceFinancialBands(rates)
        if settings.PLANILLA_MASTER_SPREADSHEET_ID
        else None
    )
    legacy = workforce is None or not workforce.applies(first)
    roster = (
        read_roster_sheet(reader, "No se puede leer Bandas/rol")
        if legacy
        else None
    )
    for row in roster.data_rows if roster else []:
        if row:
            person = normalize_name(row[0])
            bands[person] = resolve_person_band(
                row,
                roster.headers,
                rates,
                today,
            )
            for year in range(first.year, last.year + 1):
                for month in range(1, 13):
                    monthly_bands[person, year, month] = resolve_person_band(
                        row, roster.headers, rates, date(year, month, 1)
                    )
    return CostContext(
        reader,
        ids,
        frozenset(pid.casefold() for pid in ids),
        today,
        rates,
        bands,
        crossmargin,
        monthly_bands,
        workforce,
    )


def project_ids(reader: Any, account: Any = None) -> Any:
    """Lista IDs unicos del ejercicio 2026 sin las filas de totales."""
    result: dict[str, str] = {}
    excluded = (
        mpb_previous_year_ids(reader, bounds()[0].year)
        if bounds()[0].year == bounds()[1].year
        else set()
    )
    for row in reader.read_values("DataRevenue")[1:]:
        if account and (
            len(row) < 2
            or normalize_name(str(row[1] or "")) != normalize_name(account)
        ):
            continue
        if any(
            str(cell).strip().casefold()
            in {"total", "grand total", "total general", "subtotal"}
            for cell in row[:7]
        ):
            continue
        moment = to_datetime(row[6]) if len(row) > 6 else None
        if (
            moment
            and bounds()[0].year <= moment.year <= bounds()[1].year
            and len(row) > 4
            and str(row[4] or "").strip()
        ):
            pid = str(row[4]).strip()
            # An explicit financial record in the selected year remains valid
            # even if MPB says its operational contract ended in a prior year.
            result.setdefault(pid.casefold(), pid)
    from apps.portal.services.cost_project_inventory import inventory

    for identity, project in inventory(reader).items():
        if identity in excluded:
            continue
        if account and normalize_name(account) not in {
            normalize_name(name) for name in project["accounts"]
        }:
            continue
        result.setdefault(identity, project["id"])
    return sorted(result.values(), key=str.casefold)


def key(pid: Any) -> Any:
    """Identifica el costo por proyecto y mes de la banda vigente."""
    from apps.portal.services.workforce_capacity import enabled, signature

    hr_key = ""
    if enabled(bounds()[1].strftime("%Y-%m")):
        import json

        hr_key = ":hr:" + hashlib.sha256(
            json.dumps(signature(), sort_keys=True).encode()
        ).hexdigest()
    return (
        (
            "portal:revenue-cost:2026:aer-month-v7:"
            if pid.strip().upper().startswith("AER.")
            else "portal:revenue-cost:2026:v17:"
        )
        + timezone.localdate().strftime("%Y-%m")
        + ":"
        + hashlib.sha256(pid.casefold().encode()).hexdigest()
        + cache_suffix()
        + hr_key
    )


def cached_project_cost(pid: Any) -> Any:
    """Keep the last prepared per-project cut through temporary cache expiry."""
    cache_key = key(pid)
    prepared = _prepared_costs.get()
    if prepared is not None and cache_key in prepared:
        return prepared[cache_key]
    if financial_results.enabled():
        result = financial_results.read_cost(pid)
        remember_prepared_cost(pid, result)
        return result
    saved = cache.get(cache_key)
    if saved:
        if not cache.get(cache_key + ":last-known"):
            cache.set(cache_key + ":last-known", saved, 604800)
        remember_prepared_cost(pid, saved)
        return saved
    saved = cache.get(cache_key + ":last-known")
    result = {**saved, "stale": True} if saved else None
    remember_prepared_cost(pid, result)
    return result


def resolve_person_band(row: Any, headers: Any, rates: Any, today: Any) -> Any:
    """Banda del mes indicado o la última anterior válida del mismo año."""
    from apps.gse.services.cells import norm

    normalized_headers = [norm(header) for header in headers]
    for month in range(today.month, 0, -1):
        column = find_band_column(normalized_headers, month, str(today.year))
        candidate = row[column] if 0 <= column < len(row) else ""
        rate = rates.get(normalize_band(candidate))
        if (
            str(candidate).strip().casefold() != "baja"
            and rate is not None
            and rate > 0
        ):
            return candidate, headers[column]
    return "", "Sin banda vigente historica"


def resolve_entry_rate(
    context: Any, name: str, day: date, entry_id: str = ""
) -> tuple[Any, Any, Any, str]:
    """Share the existing financial rate selection with project summaries."""
    person_key = normalize_name(name)
    if hasattr(context, "monthly_bands"):
        band, band_month = context.monthly_bands.get(
            (person_key, day.year, day.month),
            ("", "Sin banda vigente historica"),
        )
    else:
        band, band_month = context.bands.get(person_key, ("", ""))
    workforce = getattr(context, "workforce", None)
    from_workforce = workforce is not None and workforce.applies(day)
    if from_workforce:
        band, band_month, _ = workforce.resolve(name, day, entry_id)
    from apps.portal.services.crossmargin_rates import crossmargin_rate

    in_crossmargin, rate = crossmargin_rate(
        getattr(context, "crossmargin", {}), name, day
    )
    if not in_crossmargin:
        rate = context.rates.get(normalize_band(band)) if band else None
    return (
        band,
        band_month,
        rate,
        "CrossMargen"
        if in_crossmargin
        else "Planilla Máster"
        if from_workforce
        else "Bandas/rol",
    )


def resolve_cost_scope(pid: Any, ids: Any, today: Any) -> Any:
    """AER/ROC .MM selects a month; ROC keeps its legacy January base rule."""
    match = re.fullmatch(
        r"((?:ROC|AER)\.[A-Z0-9]+\.\d{3})(?:\.(0[1-9]|1[0-2]))?",
        pid.strip(),
        re.IGNORECASE,
    )
    # Sprint IDs may use an underscore, space or hyphen. Clockify stores
    # their hours under the pure project ID; scope_entries selects the S# task.
    lookup = re.sub(r"[_\s-]+S\d+$", "", pid.strip(), flags=re.IGNORECASE)
    month = None
    if match:
        base, suffix = match.groups()
        lookup = base
        if suffix:
            month = int(suffix)
        elif base.upper().startswith("ROC.") and any(
            re.fullmatch(
                re.escape(base) + r"\.(0[1-9]|1[0-2])",
                candidate.strip(),
                re.IGNORECASE,
            )
            for candidate in ids
        ):
            month = 1
    if month:
        start = date(2026, month, 1)
        end = date(2026, month, calendar.monthrange(2026, month)[1])
        if start <= today <= end:
            end = today
    else:
        start, end = date(2026, 1, 1), min(today, date(2026, 12, 31))
    from apps.portal.services.financial_identity import cost_identity

    if lookup.upper().startswith("ROC."):
        lookup = cost_identity(lookup).upper()
    return lookup, start, end, month


def partition_aer_months(
    pid: Any, ids: Any, entries: Any, start: Any, end: Any
) -> Any:
    """Reserve explicit .MM months for their own financial ID."""
    parsed = re.fullmatch(
        r"(AER\.[A-Z0-9]+\.\d{3})(?:\.(0[1-9]|1[0-2]))?", pid.strip(), re.I
    )
    if not parsed:
        return entries
    base, suffix = parsed.groups()
    reserved = {
        int(m.group(1))
        for candidate in ids
        if (
            m := re.fullmatch(
                re.escape(base) + r"\.(0[1-9]|1[0-2])", candidate.strip(), re.I
            )
        )
    }
    result = []
    for entry in entries:
        if entry.entry_date is None:
            raise ValueError(
                "Registro AER sin fecha: no se puede asignar el mes sin "
                "duplicarlo"
            )
        day = entry.entry_date.date()
        if start <= day <= end and (
            day.month == int(suffix) if suffix else day.month not in reserved
        ):
            result.append(entry)
    return result


def calculate_project_cost(pid: Any, context: Any = None) -> Any:
    """Calcula horas por tarifa usando el cargador compartido de Clockify."""
    durable = financial_results.enabled()
    existing = cached_project_cost(pid) if durable else cache.get(key(pid))
    if durable and financial_results.draft() is None:
        if not existing:
            raise ValueError("Costos pendientes de preparar para este periodo.")
        return {
            k: v
            for k, v in existing.items()
            if k not in {"entries", "entry_months", "entry_details"}
        }
    if (
        not force_sources.get()
        and existing
        and existing.get("financial_grouping_version") == 3
        and existing.get("entry_metadata_version") == 2
        and "sprints" in existing
        and all("people" in group for group in existing["sprints"])
    ):
        remember_prepared_cost(pid, existing)
        return {
            k: v
            for k, v in existing.items()
            if k not in {"entries", "entry_months", "entry_details"}
        }
    reader = context.reader if context else build_sheet_repository()
    ids = context.ids if context else project_ids(reader)
    allowed = context.allowed_ids if context else {p.casefold() for p in ids}
    if pid.casefold() not in allowed:
        raise ValueError(
            "El ID no pertenece al inventario financiero del periodo"
        )
    context = context or prepare_cost_context(reader, ids)
    today = context.today
    lookup, start, end, month = resolve_cost_scope(pid, ids, today)
    if current():
        selected_start, selected_end = bounds()
        year = selected_start.year
        start = date(year, month, 1) if month else date(year, 1, 1)
        end = (
            date(year, month, calendar.monthrange(year, month)[1])
            if month
            else selected_end
        )
        if month and selected_start.year != selected_end.year:
            start, end = selected_start, selected_end
        start, end = max(start, selected_start), min(end, selected_end, today)
    sheet_dates = uses_sheet_dates(pid, reader)
    loader = (
        financial_loader(reader) if durable else build_clockify_loader(reader)
    )
    from apps.portal.services.project_task_scope import (
        validate_legacy_financial_scope,
    )

    validate_legacy_financial_scope(pid, loader)

    def load_child(child: str) -> Any:
        if sheet_dates:
            return loader.load_project(child, (start, end))
        return loader.load_project(
            child, (start, end), authoritative_range=True
        )

    entries = []
    if start <= end:
        if sheet_dates:
            entries = loader.load_project(lookup, (start, end))
        else:
            entries = loader.load_project(
                lookup, (start, end), authoritative_range=True
            )
    from apps.portal.services.project_task_scope import scope_entries

    entries = scope_entries(
        pid,
        ids,
        entries,
        loader,
        lookup,
        load_child=None if sheet_dates else load_child,
    )
    # A CR absent from DataRevenue belongs to its pure ID; the loader normally
    # excludes CR records from the base, so load these children explicitly.
    from apps.portal.services.project_task_scope import financial_variant

    registered = {
        str(r[4]).strip().casefold()
        for r in reader.read_values("DataRevenue")[1:]
        if len(r) > 4
    }
    aliases = set()
    if sheet_dates and reader.sheet_exists("Historico_Proyectos"):
        candidates = [
            str(row[2] or "").strip()
            for row in reader.read_values("Historico_Proyectos")[1:]
            if len(row) > 2
        ]
    elif sheet_dates:
        candidates = []
    else:
        registered = {project_key(value) for value in registered}
        candidates = [row["project_id"] for row in context.azure_ranges]
    for child in candidates:
        parsed = financial_variant(child)
        identity = child.casefold() if sheet_dates else project_key(child)
        if (
            parsed
            and parsed[0] == pid.strip().casefold()
            and parsed[1].startswith("CR")
            and identity not in registered
        ):
            aliases.add(child)
    entries = list(entries)
    if start <= end:
        for child in sorted(aliases):
            entries.extend(load_child(child))
    entries = partition_aer_months(pid, ids, entries, start, end)
    # Resolve names for the audit even when the base ID includes all sprints.
    task_details_complete = True
    if any(e.task_id and not e.task_name for e in entries):
        from dataclasses import replace

        from core.exceptions import DashboardError

        try:
            project = loader.find_clockify_project(lookup)
            names = (
                {
                    str(t.get("id")): str(t.get("name") or "")
                    for t in loader.load_project_tasks(project.project_id)
                }
                if project
                else {}
            )
            entries = [
                replace(e, task_name=names.get(e.task_id, ""))
                if e.task_id and not e.task_name
                else e
                for e in entries
            ]
        except (DashboardError, ValueError):
            task_details_complete = False
    from apps.portal.services.project_task_scope import (
        financial_task_tokens as task_tokens,
    )
    from apps.portal.services.project_task_scope import (
        financial_variant as variant,
    )

    base = variant(pid)[0].upper() if variant(pid) else pid
    from apps.portal.services.roc_allocation import market_for_task, task_map

    roc_tasks = task_map(reader, lookup)
    entry_details = {}
    sprint_groups: dict[str, dict[str, Any]] = {}
    people: dict[str, dict[str, Any]] = {}
    amounts = {}
    entry_months = {}
    missing_hours = 0.0
    seen = set()
    for entry in entries:
        if current() and (
            entry.entry_date is None
            or not start <= entry.entry_date.date() <= end
        ):
            continue
        if (
            current()
            and month
            and entry.entry_date
            and entry.entry_date.month != month
        ):
            continue
        if not entry.entry_id or entry.entry_id in seen:
            continue
        seen.add(entry.entry_id)
        person_key = normalize_name(entry.resource_name)
        day = entry.entry_date.date() if entry.entry_date else today
        band, band_month, rate, rate_source = resolve_entry_rate(
            context, entry.resource_name, day, entry.entry_id
        )
        person = people.setdefault(
            person_key,
            {
                "name": entry.resource_name,
                "band": str(band),
                "rate": rate,
                "band_month": band_month,
                "hours": 0,
                "cost": 0,
                "missing": False,
                "bands": set(),
                "band_months": set(),
            },
        )
        person["hours"] += entry.duration_hours
        tokens = sorted(task_tokens(entry.task_name))
        label = (
            " / ".join(tokens)
            if tokens
            else (
                "Tarea sin identificar"
                if entry.task_id and not entry.task_name
                else "General / sin task"
            )
        )
        if label == "Tarea sin identificar":
            task_details_complete = False
        group = sprint_groups.setdefault(
            label,
            {
                "label": label,
                "project_id": base + "_" + tokens[0]
                if len(tokens) == 1
                else pid,
                "hours": 0,
                "cost": 0,
                "missing_hours": 0,
                "tasks": set(),
                "people": {},
            },
        )
        group["hours"] += entry.duration_hours
        group_person = group["people"].setdefault(
            person_key,
            {
                "name": entry.resource_name,
                "band": str(band),
                "rate": rate,
                "band_month": band_month,
                "hours": 0,
                "cost": 0,
                "missing": False,
                "bands": set(),
                "band_months": set(),
            },
        )
        group_person["hours"] += entry.duration_hours
        for record in (person, group_person):
            if band:
                record["bands"].add(str(band))
            if band_month:
                record["band_months"].add(str(band_month))
        if entry.task_name:
            group["tasks"].add(entry.task_name)
        entry_details[entry.entry_id] = {
            "task": entry.task_name,
            "tags": list(entry.tags),
            "date": entry.entry_date.date().isoformat()
            if entry.entry_date
            else "",
            "hours": entry.duration_hours,
            "person": entry.resource_name,
            "band": str(band),
            "market": market_for_task(entry.task_name or "", roc_tasks),
            "rate": rate,
            "band_month": band_month,
            "rate_source": rate_source,
        }
        if rate is None or rate <= 0:
            person["missing"] = True
            missing_hours += entry.duration_hours
            group["missing_hours"] += entry.duration_hours
            group_person["missing"] = True
            continue
        amount = entry.duration_hours * rate
        person["cost"] += amount
        group["cost"] += amount
        group_person["cost"] += amount
        amounts[entry.entry_id] = amount
        if entry.entry_date is not None:
            entry_months[entry.entry_id] = entry.entry_date.strftime("%Y-%m")
    # Cuando se combinan meses, la tarifa mostrada es el promedio ponderado;
    # entry_details conserva la tarifa exacta aplicada a cada registro.
    for person in people.values():
        summarize_bands(person)
        if person["hours"] and not person["missing"]:
            person["rate"] = person["cost"] / person["hours"]
    for group in sprint_groups.values():
        for person in group["people"].values():
            summarize_bands(person)
            if person["hours"] and not person["missing"]:
                person["rate"] = person["cost"] / person["hours"]
    result = {
        "id": pid,
        "clockify_id": lookup,
        "scope_start": start.isoformat(),
        "scope_end": end.isoformat(),
        "scope_month": month,
        "cost": round(sum(amounts.values()), 2),
        "hours": round(sum(p["hours"] for p in people.values()), 2),
        "missing_hours": round(missing_hours, 2),
        "complete": missing_hours == 0,
        "people": list(people.values()),
        "financial_grouping_version": 3,
        "sprints": [
            {
                **g,
                "hours": round(g["hours"], 2),
                "cost": round(g["cost"], 2),
                "missing_hours": round(g["missing_hours"], 2),
                "tasks": sorted(g["tasks"]),
                "people": [
                    {
                        **person,
                        "hours": round(person["hours"], 2),
                        "cost": round(person["cost"], 2),
                    }
                    for person in g["people"].values()
                ],
                "complete": g["missing_hours"] == 0,
            }
            for g in sorted(sprint_groups.values(), key=lambda g: g["label"])
        ],
        "task_details_complete": task_details_complete,
        "included_ids": sorted(
            {g["project_id"] for g in sprint_groups.values()}
        ),
        "entries": amounts,
        "entry_months": entry_months,
        "entry_details": entry_details,
        "entry_metadata_version": 2,
        "rate_policy": "CrossMargen por mes; banda del mes trabajado",
    }
    remember_prepared_cost(pid, result)
    if durable:
        financial_results.record_cost(pid, result)
    else:
        cache.delete(key(pid) + ":error")
        cache.set(key(pid), result, 86400)
        cache.set(key(pid) + ":last-known", result, 604800)
    return {
        k: v
        for k, v in result.items()
        if k not in {"entries", "entry_months", "entry_details"}
    }


def summarize_bands(person: dict[str, Any]) -> None:
    """Conserva bandas y meses de origen sin atribuir una sola a todo el año."""
    person["bands"] = sorted(person["bands"])
    person["band_months"] = sorted(person["band_months"])
    person["band"] = " / ".join(person["bands"])
    if len(person["band_months"]) > 1:
        person["band_month"] = "Varios meses"


def future_project_month(pid: Any, today: Any = None) -> Any:
    """Skip costs when the whole applicable period has yet to start."""
    today = today or timezone.localdate()
    first, last = bounds()
    current_month = today.replace(day=1)
    if first.replace(day=1) > current_month:
        return True

    match = re.fullmatch(
        r"(?:AER|ROC)\.[A-Z0-9]+\.\d{3}\.(0[1-9]|1[0-2])", pid.strip(), re.I
    )
    if not match:
        return False
    month = int(match.group(1))
    occurrences = [
        date(year, month, 1)
        for year in range(first.year, last.year + 1)
        if date(year, month, calendar.monthrange(year, month)[1]) >= first
        and date(year, month, 1) <= last
    ]
    return bool(occurrences) and min(occurrences) > current_month


def empty_aer_projects() -> set[str]:
    """Confirm empty AER projects using the synchronized Clockify range."""
    from django.conf import settings

    from apps.datastore.models import ClockifyTimeEntry, SheetSnapshot
    from apps.datastore.services.clockify_catalog import read_projects
    from apps.datastore.services.clockify_store import store_state

    if force_sources.get() or not settings.CLOCKIFY_STORE_ENABLED:
        return set()
    start, end = bounds()
    end = min(end, timezone.localdate())
    if end < start:
        return set()
    _, synced = store_state()
    for index in range(
        start.year * 12 + start.month - 1, end.year * 12 + end.month
    ):
        if date(index // 12, index % 12 + 1, 1) not in synced:
            return set()
    projects = read_projects(settings.CLOCKIFY_WORKSPACE_ID) or []
    ids_by_name = {}
    duplicates = set()
    for project in projects:
        name = project.name.strip().casefold()
        if re.fullmatch(r"aer\.[a-z0-9]+\.\d{3}", name):
            if name in ids_by_name:
                duplicates.add(name)
            ids_by_name[name] = project.project_id
    links = (
        SheetSnapshot.objects.filter(name="Clockify_Vinculos")
        .values_list("rows", flat=True)
        .first()
        or []
    )
    linked = {
        match.group().casefold()
        for row in links
        for value in row
        if (
            match := re.match(
                r"AER\.[A-Z0-9]+\.\d{3}", str(value).strip(), re.I
            )
        )
    }
    recorded = set()
    rows = (
        ClockifyTimeEntry.objects.filter(
            entry_date__range=(start, end), duration_seconds__gt=0
        )
        .values_list("project_id", "project_name")
        .distinct()
    )
    names_by_id = {project_id: name for name, project_id in ids_by_name.items()}
    for project_id, name in rows:
        if project_id in names_by_id:
            recorded.add(names_by_id[project_id])
        match = re.match(r"AER\.[A-Z0-9]+\.\d{3}", name.strip(), re.I)
        if match:
            recorded.add(match.group().casefold())
    return set(ids_by_name) - duplicates - linked - recorded


def cost_summary(ids: Any = None, account: Any = None) -> Any:
    """Reuse all period costs from one published preparation."""
    with prepared_cost_scope():
        return _cost_summary(ids, account)


def _cost_summary(ids: Any = None, account: Any = None) -> Any:
    """Suma costos preparados sin duplicar registros entre proyectos."""
    ids = project_ids(build_sheet_repository(), account) if ids is None else ids
    entries = {}
    projects = []
    pending = 0
    complete = True
    future = 0
    verified_empty_aer = None
    for pid in ids:
        if future_project_month(pid):
            future += 1
            projects.append(
                {
                    "id": pid,
                    "cost": None,
                    "hours": None,
                    "complete": False,
                    "future": True,
                    "status": "future",
                }
            )
            continue
        result = account_project_cost(pid, account)
        if result is None and re.fullmatch(r"AER\.[A-Z0-9]+\.\d{3}", pid, re.I):
            if verified_empty_aer is None:
                verified_empty_aer = empty_aer_projects()
            if pid.casefold() in verified_empty_aer:
                result = {
                    "entries": {},
                    "cost": 0,
                    "hours": 0,
                    "complete": True,
                }
        if result:
            entries.update(result["entries"])
            complete = complete and result["complete"]
            projects.append(
                {
                    "id": pid,
                    "cost": result["cost"],
                    "hours": result["hours"],
                    "complete": result["complete"],
                    "missing_hours": result.get("missing_hours", 0),
                    "missing_people": [
                        p["name"]
                        for p in result.get("people", [])
                        if p.get("missing")
                    ],
                }
            )
        else:
            pending += 1
            projects.append(
                {
                    "id": pid,
                    "cost": None,
                    "hours": None,
                    "complete": False,
                    "error": project_cost_error(pid),
                }
            )
    return {
        "projects": projects,
        "cost": round(sum(entries.values()), 2),
        "pending": pending,
        "future": future,
        "consulted": len(projects) - pending - future,
        "complete": pending == 0 and complete,
        "band_month": timezone.localdate().strftime("%Y-%m"),
        "deduplicated_entries": len(entries),
    }


def account_project_cost(pid: str, account: str | None = None) -> Any:
    """Recorta ROC al mismo mercado en resumen y detalle de cuenta."""
    saved = cached_project_cost(pid)
    if not account or not str(pid).upper().startswith("ROC."):
        return saved
    from apps.portal.services.roc_allocation import account_scope

    return account_scope(saved, pid, account, build_sheet_repository())


def project_cost_error(pid: str) -> Any:
    """Read preparation errors from the same source generation as costs."""
    return (
        financial_results.cost_error(pid)
        if financial_results.enabled()
        else cache.get(key(pid) + ":error")
    )

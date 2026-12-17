"""Prepare monthly billability and native investment/history projections."""

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict
from datetime import date
from typing import Any

from django.utils import timezone

from apps.datastore.models import ClockifyMonthSync
from apps.datastore.services.evidence_store import canonical_bytes
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services.operational_codec import encode
from core.data_cache import read_revision
from core.utils.source_refresh import force_sources


def selection_parameters(
    projects: Iterable[Any],
    *,
    suspended: bool = False,
    date_range: tuple[date, date] | None = None,
) -> dict[str, Any]:
    """Retain every input used by the native projection, without collisions."""
    attributes = (
        "project_id",
        "name",
        "client",
        "manager",
        "service",
        "start",
        "end",
        "budget",
    )
    values = [
        [
            *(getattr(project, field, None) for field in attributes),
            getattr(project, "status_code", "") == "sus",
        ]
        for project in projects
    ]
    values.sort(key=lambda row: str(row[0]))
    return {
        "selection": hashlib.sha256(
            canonical_bytes(encode(values))
        ).hexdigest(),
        "suspended": suspended,
        "range": [d.isoformat() for d in date_range] if date_range else None,
    }


def prepare_details(
    *, months: list[str] | None = None, only_stale: bool = False
) -> dict[str, Any]:
    """Atomically prepare local sources without changing approved closes."""
    from apps.portal.services.facturability_loader import (
        _calculate_month_sources,
    )

    if months is None:
        from apps.portal.services.capacity_cutoff import source_date

        last_month = source_date().strftime("%Y-%m")
        months = sorted(
            {
                value.strftime("%Y-%m")
                for value in ClockifyMonthSync.objects.filter(
                    month__year=timezone.localdate().year
                ).values_list("month", flat=True)
            }
            | {
                p["month"]
                for p in OperationalPreparation.objects.filter(
                    kind="facturability"
                ).values_list("parameters", flat=True)
            }
            | {last_month}
        )
        months = [month for month in months if month <= last_month]
    revision = read_revision()
    with sync_lock("operational:details", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación de detalles en curso."}
        token = force_sources.set(False)
        try:
            with store.preparation_scope() as state:
                errors = []
                for month in months:
                    parameters = {"month": month}
                    saved = (
                        store.read("facturability", parameters)
                        if only_stale
                        else None
                    )
                    if saved is not None:
                        if saved["error"]:
                            errors.append(saved["error"])
                        continue
                    source = _calculate_month_sources(month)
                    store.stage(
                        "facturability",
                        parameters,
                        asdict(source),
                        complete=not source.error,
                    )
                    if source.error:
                        errors.append(source.error)
                reports = _prepare_investment()
                for report in reports:
                    if not report.get("complete"):
                        errors.append(
                            report.get("error") or "Inversión parcial."
                        )
                for inputs, value, complete in state.blocks.values():
                    if not complete:
                        errors.append(value.get("error") or inputs["kind"])
                store.publish(state, revision)
                return {
                    "ok": not errors,
                    "error": "; ".join(dict.fromkeys(errors)),
                }
        finally:
            force_sources.reset(token)


def _prepare_investment() -> list[dict[str, Any]]:
    """Use the same EVA populations as Operativa and DM's native services."""
    from apps.portal.services.eva_inventory_view import load_inventory_eva
    from apps.portal.services.eva_loader import load_eva1, load_eva2
    from apps.portal.services.operational_sources import (
        eva_projects,
        manager_monthly_history,
        tagged_investment,
    )

    aer, ixb = load_eva1(), load_eva2(current=True)
    inventory = load_inventory_eva(timezone.localdate())
    if aer.error or ixb.error or not inventory.get("extraction"):
        raise ValueError(
            aer.error or ixb.error or "Inventario pendiente de preparar."
        )
    reports = [
        tagged_investment([*inventory["eva"].projects, *aer.view.projects])
    ]
    visible = {p.project_id for p in eva_projects(ixb, aer)}
    managers: dict[str, list[Any]] = defaultdict(list)
    sources: list[Any] = [*ixb.view.projects, *aer.view.projects]
    for project in {p.project_id: p for p in sources}.values():
        if project.project_id in visible:
            managers[project.manager].append(project)
    for manager, projects in managers.items():
        reports.append(tagged_investment(projects, include_suspended=True))
        reports.append(manager_monthly_history(manager, projects))
    return reports


def prepare_facturability_month(month: str) -> None:
    """Refresh the exact corrected month within the caller's transaction."""
    from apps.portal.services.facturability_loader import (
        _calculate_month_sources,
    )

    revision = read_revision()
    with store.preparation_scope() as state:
        result = _calculate_month_sources(month)
        if result.error:
            raise ValueError(result.error)
        store.stage("facturability", {"month": month}, asdict(result))
        store.publish(state, revision)


def prepare_known_facturability_cuts(
    *, months: list[str] | None = None
) -> dict[str, Any]:
    """Refresh current and known monthly cuts independently of EVA reports."""
    from apps.portal.services.capacity_cutoff import (
        applied_cutoff,
        configured_cutoff,
        source_date,
    )
    from apps.portal.services.facturability_loader import (
        _calculate_month_sources,
    )

    last_month = source_date().strftime("%Y-%m")
    selections = {
        (p["month"], p["capacity_cutoff"])
        for p in OperationalPreparation.objects.filter(
            kind="facturability"
        ).values_list("parameters", flat=True)
        if "capacity_cutoff" in p and p["month"] <= last_month
    }
    # A new synchronized month has no preparation metadata yet. Also prepare
    # the calling process's cut, even if only another web cut was known.
    current_months = (
        set(months or [])
        if months is not None
        else {
            value.strftime("%Y-%m")
            for value in ClockifyMonthSync.objects.filter(
                month__year=source_date().year
            ).values_list("month", flat=True)
            if value.strftime("%Y-%m") <= last_month
        }
        | {month for month, _ in selections}
    )
    if months is not None:
        selections = {
            (month, cut) for month, cut in selections if month in months
        }
    current = {(month, configured_cutoff()) for month in current_months}
    selections.update(current)
    errors = []
    with sync_lock("operational:facturability-cuts", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación de cortes en curso."}
        # Publish the current cut before spending time on older manual cuts.
        ordered = [*sorted(current), *sorted(selections - current)]
        for month, cut in ordered:
            with applied_cutoff(cut):
                saved = store.read("facturability", {"month": month})
                if saved is not None:
                    if saved["error"]:
                        errors.append(f"{month}: {saved['error']}")
                    continue
                revision = read_revision()
                # Separate drafts avoid reusing an index built for another cut.
                with store.preparation_scope() as state:
                    source = _calculate_month_sources(month)
                    store.stage(
                        "facturability",
                        {"month": month},
                        asdict(source),
                        complete=not source.error,
                    )
                    store.publish(state, revision)
                if source.error:
                    errors.append(f"{month}: {source.error}")
    return {"ok": not errors, "error": "; ".join(dict.fromkeys(errors))}

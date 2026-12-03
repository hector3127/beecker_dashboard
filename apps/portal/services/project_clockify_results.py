"""Native Clockify project reads prepared from synchronized local sources."""

from typing import Any, cast

from apps.clockify import project_rpc
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from core.data_cache import read_revision
from core.exceptions import DashboardError
from core.utils.source_refresh import force_sources

KINDS = {
    name: "project_clockify_" + name
    for name in ("range", "stages", "entries", "tasks")
}
KINDS["cost"] = "project_cost"


def read(section: str, project_id: object) -> dict[str, Any]:
    """Authorization stays in the endpoint; new IDs calculate locally only."""
    kind = KINDS[section]
    clean = str(project_id or "").strip()
    saved = store.read(kind, {"project_id": clean})
    return saved if saved is not None else calculate(section, clean)[0]


def calculate(section: str, project_id: str) -> tuple[dict[str, Any], bool]:
    """Reuse the native builders; never publish, write sources or use HTTP."""
    from apps.daily.services.ixs_store import run_safely

    tasks_complete = True

    def load() -> dict[str, Any]:
        if section == "cost":
            from apps.portal.services.project_consumed_cost import calculate

            return calculate(project_id)
        source = store.reader()
        if section == "range":
            return project_rpc.project_range(source, project_id)
        if section == "stages":
            return project_rpc.project_stages(source, project_id)
        loader = store.loader(allow_unprepared=True)
        if section == "entries":
            return project_rpc.project_entries(
                source, project_id, loader=loader
            )

        def tasks(clockify_id: str) -> list[dict[str, Any]]:
            nonlocal tasks_complete
            try:
                return cast(
                    list[dict[str, Any]], loader.load_project_tasks(clockify_id)
                )
            except DashboardError:
                tasks_complete = False
                raise

        return project_rpc.tasks_summary(
            source, project_id, loader=loader, load_tasks=tasks
        )

    token = force_sources.set(False)
    try:
        value = run_safely(load)
    finally:
        force_sources.reset(token)
    complete = bool(value.get("ok")) and tasks_complete
    if section == "cost":
        complete = complete and bool(value.get("complete"))
    if section == "range":
        complete = complete and bool(
            value.get("fechaInicio") and value.get("fechaFin")
        )
    return value, complete


def known_projects(projects: list[str] | None = None) -> set[str]:
    """Discover the current population and previously prepared project IDs."""
    if projects is None:
        population = store.population()
        if population is None:
            from apps.portal.services.executive_population import (
                population as current_population,
            )

            population = current_population(reader=store.reader())
        projects = [row["id"] for row in population]
    selected = {pid.strip() for pid in projects if pid.strip()}
    selected.update(
        params["project_id"]
        for params in OperationalPreparation.objects.filter(
            kind__in=[*KINDS.values(), "project_base"]
        ).values_list("parameters", flat=True)
    )
    return selected


def prepare(
    *,
    projects: list[str] | None = None,
    only_stale: bool = False,
    sections: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Publish project sections after sync, fenced by the source generation."""
    revision = read_revision()
    selected = known_projects(projects)
    failures = []
    with sync_lock("operational:project-clockify", 7200) as acquired:
        if not acquired:
            return {
                "ok": False,
                "error": "Preparación Clockify de proyectos en curso.",
            }
        with store.preparation_scope() as state:
            for pid in sorted(selected):
                for section, kind in KINDS.items():
                    if sections is not None and section not in sections:
                        continue
                    params = {"project_id": pid}
                    ready = (
                        store._complete(kind, params) if only_stale else None
                    )
                    if ready is not None:
                        if not ready:
                            failures.append(section + ": " + pid)
                        continue
                    value, complete = calculate(section, pid)
                    store.stage(kind, params, value, complete=complete)
                    if not complete:
                        failures.append(section + ": " + pid)
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(failures)}

"""Synchronize task metadata for known dashboard projects outside requests."""

from typing import Any

from django.conf import settings

from apps.clockify.exceptions import ClockifyRequestError
from apps.clockify.services.clockify_client import ClockifyClient
from apps.datastore.models import ClockifyProjectRecord
from apps.datastore.services.clockify_catalog import (
    recover_report_projects,
    save_tasks,
)
from apps.portal.services import operational_results as store
from apps.portal.services.project_clockify_results import known_projects
from core.exceptions import DashboardError
from core.utils.parallel import map_in_parallel


def resolve_projects(
    projects: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Use the native matching rules, without loading hours or inventing IDs."""
    selected = known_projects(projects)
    recorded = set(
        ClockifyProjectRecord.objects.filter(
            catalog__workspace_id=settings.CLOCKIFY_WORKSPACE_ID
        ).values_list("external_id", flat=True)
    )
    resolved: set[str] = set()
    errors = []
    with store.preparation_scope():
        loader = store.loader(allow_unprepared=True)
        for pid in sorted(selected):
            try:
                project = loader.find_clockify_project(pid)
                if project is None or project.project_id not in recorded:
                    errors.append(
                        pid + ": sin coincidencia única en el catálogo local."
                    )
                else:
                    resolved.add(project.project_id)
            except DashboardError as error:
                errors.append(pid + ": " + error.detail)
    return sorted(resolved), errors


def download(project_id: str) -> tuple[list[dict[str, Any]] | None, str]:
    """Each worker owns its HTTP client; only the parent publishes to DB."""
    try:
        client = ClockifyClient(settings.CLOCKIFY_API_KEY)
        return client.list_project_tasks(
            settings.CLOCKIFY_WORKSPACE_ID, project_id
        ), ""
    except ClockifyRequestError as error:
        status = str(error.status_code) if error.status_code else "sin conexión"
        reason = (
            "; la clave no tiene acceso a las tareas del proyecto"
            if error.status_code == 403
            else ""
        )
        return None, f"Tasks {project_id}: Clockify respondió {status}{reason}."
    except (DashboardError, ValueError) as error:
        return None, f"Tasks {project_id}: {type(error).__name__}"


def sync_tasks(projects: list[str] | None = None) -> dict[str, Any]:
    """Called under read-sources lock; failed downloads keep valid old tasks."""
    recover_report_projects(settings.CLOCKIFY_WORKSPACE_ID)
    ids, errors = resolve_projects(projects)
    saved = count = 0
    outcomes = map_in_parallel(download, ids, 4)
    for pid, (tasks, error) in zip(ids, outcomes, strict=True):
        if tasks is None:
            errors.append(error)
            continue
        try:
            save_tasks(settings.CLOCKIFY_WORKSPACE_ID, pid, tasks)
            saved += 1
            count += len(tasks)
        except (DashboardError, ValueError) as error:
            errors.append(f"Tasks {pid}: {type(error).__name__}")
    return {
        "projects": len(ids),
        "saved": saved,
        "tasks": count,
        "errors": errors,
    }

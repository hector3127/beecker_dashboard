"""Account projects with 2026 activity and evidenced account aliases."""

from collections import defaultdict
from typing import Any

from apps.clockify.services.clockify_client import ClockifyProject
from apps.clockify.services.project_matcher import resolve_clockify_project
from apps.clockify.services.time_entry_loader import load_project_links
from apps.datastore.models import ClockifyTimeEntry, Project
from apps.portal.services.project_task_scope import financial_variant
from core.utils.text import normalize_name


def extend_catalog(
    catalog: dict[str, Any],
    client: str,
    source: list[list[Any]],
    projects: list[dict[str, Any]],
    activity: list[ClockifyProject],
    links: dict[str, str],
) -> dict[str, Any]:
    """Accept an abbreviated account only through an exact shared project ID."""
    owners = defaultdict(set)
    for row in source[1:]:
        if len(row) > 4 and row[1] and row[4]:
            owners[str(row[4]).strip().casefold()].add(
                normalize_name(str(row[1]))
            )
    aliases = defaultdict(set)
    for row in projects:
        aliases[normalize_name(row["client__name"])].update(
            owners[row["internal_id"].casefold()]
        )
    name = normalize_name(client)
    result = dict(catalog)
    for row in projects:
        owner = normalize_name(row["client__name"])
        if owner != name and aliases[owner] != {name}:
            continue
        pid = row["internal_id"]
        child = financial_variant(pid)
        if pid.casefold() in result:
            item = result[pid.casefold()]
            if owner != name and aliases[owner] == {name}:
                result[pid.casefold()] = {
                    **item,
                    "accounts": {
                        client if normalize_name(account) == owner else account
                        for account in item["accounts"]
                    },
                }
            continue
        if child and child[0] in result:
            continue
        if resolve_clockify_project(pid, activity, links):
            result[pid.casefold()] = {"id": pid, "accounts": {client}}
    return result


def account_activity_catalog(
    reader: Any, catalog: dict[str, Any], client: str, *, year: int = 2026
) -> dict[str, Any]:
    """Read only synchronized 2026 activity; do not infer links by prefixes."""
    activity = [
        ClockifyProject(pid, name)
        for pid, name in ClockifyTimeEntry.objects.filter(month__year=year)
        .order_by()
        .values_list("project_id", "project_name")
        .distinct()
    ]
    return extend_catalog(
        catalog,
        client,
        reader.read_values("DataRevenue"),
        list(
            Project.objects.exclude(
                sources__in=[["CatalagoProyectos"], ["CatalogoProyectos"]]
            ).values("internal_id", "client__name")
        ),
        activity,
        load_project_links(reader),
    )

"""Account investment IDs are matched by an unambiguous nomenclature."""

import re
from collections import defaultdict
from typing import Any

from django.conf import settings

from apps.datastore.models import ClockifyProjectRecord
from core.utils.text import normalize_name

ZERO_ID = re.compile(
    r"(?<![A-Z0-9.])(?:(?:AER|TYM|ROC)\.)?([A-Z0-9]+)\.0{2,3}(?![A-Z0-9.])",
    re.I,
)


def is_investment(pid: str) -> bool:
    """Recognize an exact zero investment project ID."""
    return bool(ZERO_ID.fullmatch(pid.strip()))


def investment_projects(
    reader: Any, project_names: Any = None
) -> dict[str, Any]:
    """Resolve zero IDs only for a unique account prefix."""
    owners: defaultdict[str, dict[str, str]] = defaultdict(dict)
    for row in reader.read_values("DataRevenue")[1:]:
        if len(row) < 5 or not row[1]:
            continue
        match = re.match(
            r"^(?:(?:AER|TYM|ROC)\.)?([A-Z0-9]+)\.", str(row[4]).strip(), re.I
        )
        if match:
            owners[match[1].upper()][normalize_name(str(row[1]))] = str(
                row[1]
            ).strip()
    result: dict[str, Any] = {}
    if not owners:
        return result
    if project_names is None and not settings.CLOCKIFY_STORE_ENABLED:
        return result
    names = (
        project_names
        if project_names is not None
        else ClockifyProjectRecord.objects.filter(
            catalog__workspace_id=settings.CLOCKIFY_WORKSPACE_ID
        )
        .values_list("name", flat=True)
        .distinct()
    )
    for name in names:
        match = ZERO_ID.search(name)
        if not match:
            continue
        accounts = owners.get(match[1].upper(), {})
        if len(accounts) == 1:
            pid = match[0].upper()
            result[pid.casefold()] = {
                "id": pid,
                "accounts": set(accounts.values()),
                "investment": True,
            }
    return result

"""Exclusive revenue months for shared financial project IDs."""

from calendar import monthrange
from collections import defaultdict
from datetime import date
from typing import Any

from django.utils import timezone

from apps.portal.services.executive_period import contains
from apps.portal.services.financial_identity import cost_identity
from apps.portal.services.revenue import REVENUE_STATUSES
from apps.portal.services.roc_allocation import country, task_map
from core.utils.dates import to_datetime
from core.utils.text import normalize_name


def month_owners(source: list[Any]) -> dict[Any, set[Any]]:
    """Column G owns a calendar month; repeated lines do not create owners."""
    from apps.portal.services.opportunity_profitability import (
        excluded_service,
        number,
    )

    result = defaultdict(set)
    for row in source[1:]:
        if (
            len(row) < 8
            or str(row[0]).strip().casefold() not in REVENUE_STATUSES
        ):
            continue
        day = to_datetime(row[6])
        if day is None or not contains(day) or not str(row[2] or "").strip():
            continue
        amount = number(row[7])
        if (
            amount is None
            or not amount
            or excluded_service(row[3], row[4], row[2])
        ):
            continue
        owner = (normalize_name(str(row[1])), normalize_name(str(row[2])))
        result[(cost_identity(str(row[4])), day.strftime("%Y-%m"))].add(owner)
    return dict(result)


def subset(saved: dict[str, Any], selected: set[str]) -> dict[str, Any]:
    """Rebuild hours, people and costs from the same selected entry IDs."""
    details = {
        key: value
        for key, value in saved.get("entry_details", {}).items()
        if key in selected
    }
    amounts = {
        key: value
        for key, value in saved.get("entries", {}).items()
        if key in selected
    }
    people: dict[str, dict[str, Any]] = {}
    missing = 0.0
    for key, detail in details.items():
        hours = float(detail.get("hours", 0))
        name = detail.get("person", "")
        person = people.setdefault(
            name,
            {
                "name": name,
                "band": detail.get("band", ""),
                "rate": detail.get("rate"),
                "band_month": detail.get("band_month", ""),
                "hours": 0.0,
                "cost": 0.0,
                "missing": False,
            },
        )
        person["hours"] += hours
        person["cost"] += amounts.get(key, 0)
        if key not in amounts:
            missing += hours
            person["missing"] = True
    for person in people.values():
        person["hours"] = round(person["hours"], 2)
        person["cost"] = round(person["cost"], 2)
    return {
        **saved,
        "entries": amounts,
        "entry_details": details,
        "entry_months": {
            key: value
            for key, value in saved.get("entry_months", {}).items()
            if key in selected
        },
        "hours": round(
            sum(float(d.get("hours", 0)) for d in details.values()), 2
        ),
        "cost": round(sum(amounts.values()), 2),
        "missing_hours": round(missing, 2),
        "people": list(people.values()),
        "sprints": [],
        "complete": bool(saved.get("complete")) and missing == 0,
    }


def opportunity_scope(
    saved: Any,
    pid: str,
    account: str,
    opportunity: str,
    ownership: dict[Any, set[Any]],
) -> tuple[Any, dict[str, Any]]:
    """For shared IDs, assign only months exclusive to this opportunity."""
    identity = (normalize_name(account), normalize_name(opportunity))
    market = saved.get("roc_market") if saved else ""
    relevant = {
        month: {o for o in owners if not market or country(o[0]) == market}
        for (project, month), owners in ownership.items()
        if project == cost_identity(pid)
    }
    requested = {
        month for month, owners in relevant.items() if identity in owners
    }
    exclusive = {month for month in requested if relevant[month] == {identity}}
    overlaps = requested - exclusive
    all_owners = set().union(*relevant.values()) if relevant else set()
    active_owners = set().union(
        *(
            owners
            for month, owners in relevant.items()
            if month <= timezone.localdate().strftime("%Y-%m")
        )
    )
    shared_id = (
        len(active_owners) > 1
        or bool(active_owners and identity not in active_owners)
        or (not active_owners and len(all_owners) > 1)
        or not requested
    )
    info = {
        "requested_months": sorted(requested),
        "exclusive_months": sorted(exclusive),
        "overlap_months": sorted(overlaps),
        "applied": shared_id,
    }
    if not saved or not shared_id:
        return saved, info
    selected = {
        key
        for key, month in saved.get("entry_months", {}).items()
        if month in exclusive
    }
    scoped = subset(saved, selected)
    unknown_dates = (
        set(saved.get("entries", {})) | set(saved.get("entry_details", {}))
    ) - set(saved.get("entry_months", {}))
    metadata_missing = bool(selected - set(scoped["entry_details"])) or bool(
        unknown_dates
    )
    scoped["complete"] = (
        scoped["complete"] and not overlaps and not metadata_missing
    )
    scoped["scope_months"] = sorted(exclusive)
    scoped["overlap_months"] = sorted(overlaps)
    scoped["allocation_pending"] = bool(
        overlaps or metadata_missing or not requested
    )
    if exclusive:
        first, last = sorted(exclusive)[0], sorted(exclusive)[-1]
        year, month = map(int, last.split("-"))
        scoped["scope_start"] = max(
            saved.get("scope_start") or first + "-01", first + "-01"
        )
        scoped["scope_end"] = min(
            saved.get("scope_end")
            or date(year, month, monthrange(year, month)[1]).isoformat(),
            date(year, month, monthrange(year, month)[1]).isoformat(),
        )
    else:
        scoped["scope_start"] = scoped["scope_end"] = ""
    if not exclusive or (not selected and metadata_missing):
        scoped["hours"] = scoped["cost"] = None
    return scoped, info


def filter_evidence(saved: Any, pid: str, reader: Any) -> dict[str, Any]:
    """Expose the real BOT/task selection, without claiming a tag filter."""
    if not saved or not pid.upper().startswith("ROC."):
        return {}
    import re

    lookup = saved.get("clockify_id") or cost_identity(pid).upper()
    mapping = task_map(reader, lookup)
    details = saved.get("entry_details", {}).values()
    tasks = sorted({d.get("task", "") for d in details if d.get("task")})
    tags = sorted(
        {
            str(tag)
            for d in saved.get("entry_details", {}).values()
            for tag in d.get("tags", [])
        }
    )
    bots = sorted(
        {
            bot
            for bot in mapping
            for task in tasks
            if re.search(
                r"(?<![a-z0-9])" + re.escape(bot) + r"(?![a-z0-9])",
                task.casefold(),
            )
        }
    )
    return {
        "criterion": "BOT/tarea y país/mercado de ROC",
        "market": saved.get("roc_market")
        or ", ".join(
            sorted(
                {
                    d.get("market", "")
                    for d in saved.get("entry_details", {}).values()
                    if d.get("market")
                }
            )
        ),
        "bots": bots,
        "tasks": tasks,
        "tags": tags,
        "tag_filter": False,
        "tags_available": saved.get("entry_metadata_version") == 2,
    }


def load_opportunity_detail(
    reader: Any, pid: str, account: str, opportunity: str
) -> Any:
    """Validate ownership and return the same exclusive slice as the table."""
    from apps.portal.services.revenue_costs import (
        cached_project_cost,
        calculate_project_cost,
    )
    from apps.portal.services.roc_allocation import account_scope

    source = reader.read_values("DataRevenue")
    if not any(
        len(row) > 6
        and str(row[4]).strip().casefold() == pid.strip().casefold()
        and normalize_name(str(row[1])) == normalize_name(account)
        and normalize_name(str(row[2])) == normalize_name(opportunity)
        and contains(to_datetime(row[6]))
        for row in source[1:]
    ):
        return None
    raw = cached_project_cost(pid)
    if not raw or raw.get("entry_metadata_version") != 2:
        calculate_project_cost(pid)
        raw = cached_project_cost(pid)
    saved = account_scope(raw, pid, account, reader)
    scoped, info = opportunity_scope(
        saved, pid, account, opportunity, month_owners(source)
    )
    if not scoped:
        return None
    result = {
        k: v
        for k, v in scoped.items()
        if k not in {"entries", "entry_details", "entry_months"}
    }
    result["scope_months"] = info["exclusive_months"] if info["applied"] else []
    result["overlap_months"] = info["overlap_months"]
    result["filter_evidence"] = filter_evidence(scoped, pid, reader)
    if info["applied"] and not info["exclusive_months"]:
        result["scope_start"] = result["scope_end"] = ""
    return result

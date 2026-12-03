"""Attribute shared ROC entries by exact BOT task and country/market."""

import re
from collections import defaultdict
from typing import Any

from apps.portal.services.financial_identity import cost_identity
from core.utils.text import normalize_name

COUNTRIES = {
    "mexico": ("mexico", "mex", "mx"),
    "venezuela": ("venezuela", "ven", "ve"),
    "colombia": ("colombia", "col", "co"),
    "ecuador": ("ecuador", "ecu", "ec"),
    "brasil": ("brasil", "brazil", "bra", "br"),
    "chile": ("chile", "chl", "cl"),
    "peru": ("peru", "per", "pe"),
    "argentina": ("argentina", "arg", "ar"),
    "trinidad y tobago": ("trinidad y tobago", "trinidad", "tto", "tt"),
    "guatemala": ("guatemala", "gtm", "gt"),
    "estados unidos": ("estados unidos", "united states", "usa", "us"),
}


def country(value: Any) -> str:
    """Canonical country token from a country, market or account name."""
    text = normalize_name(str(value or ""))
    found = set()
    for canonical, aliases in COUNTRIES.items():
        if any(
            (len(a) > 2 or text == a or text.endswith(" " + a))
            and re.search(r"(?<![a-z])" + re.escape(a) + r"(?![a-z])", text)
            for a in aliases
        ):
            found.add(canonical)
    return next(iter(found)) if len(found) == 1 else ""


def task_map(reader: Any, pid: str) -> dict[str, set[str]]:
    """Deduplicated BOT-to-market relationships from ROC columns B:E."""
    result = defaultdict(set)
    if not pid.upper().startswith("ROC.") or not reader.sheet_exists("ROC"):
        return {}
    base = re.sub(r"\.(0[1-9]|1[0-2])$", "", cost_identity(pid).upper())
    for row in reader.read_values("ROC")[1:]:
        if len(row) < 5 or cost_identity(str(row[3])).upper() != base:
            continue
        bot = str(row[4] or "").strip()
        if bot.endswith(".0"):
            bot = bot[:-2]
        market = country(row[2]) or country(row[1])
        if bot and market:
            result[bot.casefold()].add(market)
    return dict(result)


def market_for_task(task: str, mapping: dict[str, set[str]]) -> str:
    """Match BOT tokens exactly; conflicting markets remain unassigned."""
    matches = set()
    for bot, markets in mapping.items():
        if re.search(
            r"(?<![a-z0-9])" + re.escape(bot) + r"(?![a-z0-9])", task.casefold()
        ):
            matches.update(markets)
    return next(iter(matches)) if len(matches) == 1 else ""


def account_scope(saved: Any, pid: str, account: str, reader: Any) -> Any:
    """Return only the account's market; unidentified hours stay pending."""
    if not saved or not account or not pid.upper().startswith("ROC."):
        return saved
    base = re.sub(r"\.(0[1-9]|1[0-2])$", "", cost_identity(pid))
    owners = {
        normalize_name(str(row[1]))
        for row in reader.read_values("DataRevenue")[1:]
        if len(row) > 4
        and re.sub(r"\.(0[1-9]|1[0-2])$", "", cost_identity(str(row[4])))
        == base
    }
    if len(owners) <= 1:
        return saved
    market = country(account)
    details = saved.get("entry_details", {})
    from apps.portal.services.opportunity_cost_scope import subset

    picked = {
        key
        for key, value in details.items()
        if market and value.get("market") == market
    }
    unknown = [
        key
        for key in (set(details) | set(saved.get("entries", {})))
        if not details.get(key, {}).get("market")
    ]
    scoped = subset(saved, picked)
    return {
        **scoped,
        "complete": bool(market) and scoped["complete"] and not unknown,
        "roc_market": market,
        "allocation_pending_entries": len(unknown),
        "allocation_note": (
            "ROC por BOT y país; registros sin cruce pendientes de asignación."
        ),
    }

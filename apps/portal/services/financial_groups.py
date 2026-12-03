"""Explicit account groups summed from the same prepared financial evidence."""

import re
import unicodedata
from typing import Any

from django.urls import reverse

from apps.portal.models import FinancialAccountGroup
from apps.portal.services.executive_period import query_string


def group_name(name: str) -> str | None:
    """Recognize only the agreed brands, optionally followed by a country."""
    key = unicodedata.normalize("NFKD", name.casefold())
    key = "".join(c for c in key if not unicodedata.combining(c))
    key = re.sub(r"[^a-z0-9]+", " ", key).strip()
    countries = (
        r"(?:mexico|mx|venezuela|peru|chile|ecuador|argentina|colombia|"
        r"brasil|brazil|usa|united states|estados unidos)"
    )
    for brand, label in (
        (r"nestle|nestlle", "Nestlé"),
        (r"arca continental", "Arca Continental"),
    ):
        if re.fullmatch(rf"(?:{brand})(?: {countries})?", key):
            return label
    return None


def available(scope: Any) -> list[dict[str, Any]]:
    """A partial account scope must never disclose other group members."""
    from apps.datastore.models import Client

    catalog = list(Client.objects.values_list("name", flat=True))
    result = []
    for group in FinancialAccountGroup.objects.prefetch_related("members"):
        names = [member.account for member in group.members.all()]
        canonical = group_name(group.name)
        if canonical:
            names = sorted(
                set(names)
                | {name for name in catalog if group_name(name) == canonical}
            )
        if names and all(scope.allows_account(name) for name in names):
            result.append(
                {
                    "id": group.pk,
                    "name": group.name,
                    "members": names,
                    "url": reverse("portal:financial_group", args=[group.pk])
                    + ("?" + query_string() if query_string() else ""),
                }
            )
    return result


def consolidate(
    group: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    """Deduplicate Clockify records across members; do not average margins."""
    from apps.portal.services.opportunity_profitability import (
        build_opportunities,
    )
    from apps.portal.services.revenue_costs import prepared_cost_scope

    with prepared_cost_scope():
        report = build_opportunities(include_entries=True)
    members = [row for row in rows if row["name"] in group["members"]]
    entries: dict[str, float] = {}
    complete = True
    ids = set()
    revenue = 0.0
    observed = set()
    for account in report["accounts"]:
        if account["account"] not in group["members"]:
            continue
        observed.add(account["account"])
        ids.update(account.get("_ids", []))
        revenue += account.get("period_revenue") or 0
        complete = complete and not account.get("cost_partial", False)
        if account.get("_entries") is None or (
            account.get("cost") and not account.get("_entries")
        ):
            complete = False
        for entry_id, amount in (account.get("_entries") or {}).items():
            if entry_id in entries and entries[entry_id] != amount:
                complete = False
            # A conflict remains pending; keep the first observed valuation.
            entries.setdefault(entry_id, amount)
    cost = round(sum(entries.values()), 2)
    complete = complete and all(row["name"] in observed for row in members)
    profit = round(revenue - cost, 2)
    return {
        **group,
        "rows": members,
        "revenue": revenue,
        "cost": cost,
        "gross_profit": profit,
        "margin": profit / revenue * 100 if revenue else None,
        "partial": not complete or any(row.get("pending") for row in members),
        "projects": len(ids),
    }


def grouped_rows(
    rows: list[dict[str, Any]], groups: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Replace visible countries by one group; retain individual drill-down."""
    from apps.portal.services.account_profitability import (
        rank_financial_accounts,
    )

    result = list(rows)
    for group in groups:
        members = [row for row in result if row["name"] in group["members"]]
        if not members:
            continue
        total = consolidate(group, rows)
        result = [row for row in result if row not in members]
        result.append(
            {**total, "pending": int(total["partial"]), "is_group": True}
        )
    return rank_financial_accounts(result)["accounts"]

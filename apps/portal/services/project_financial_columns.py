"""Financial columns from exact DataRevenue project rows, without proration."""

from collections import defaultdict
from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.portal.services.executive_period import contains
from apps.portal.services.investment_accounts import is_investment
from apps.portal.services.opportunity_profitability import (
    excluded_service,
    number,
    sold_percent,
)
from apps.portal.services.revenue import INVOICE_STATUSES, REVENUE_STATUSES
from core.utils.dates import to_datetime
from core.utils.text import normalize_name


def enrich(projects: list[Any], reader: Any, account: str = "") -> None:
    """Use G dates and H amounts once per source row, grouped by exact ID."""
    groups: Any = defaultdict(list)
    for row in reader.read_values("DataRevenue")[1:]:
        if (
            len(row) < 8
            or str(row[0]).strip().casefold() not in REVENUE_STATUSES
            or not contains(to_datetime(row[6]))
            or excluded_service(row[3], row[4], row[2])
            or (
                account
                and normalize_name(str(row[1])) != normalize_name(account)
            )
            or any(
                str(c).strip().casefold()
                in {"total", "subtotal", "grand total", "total general"}
                for c in row[:7]
            )
        ):
            continue
        amount = number(row[7])
        if amount is not None and str(row[4] or "").strip():
            groups[str(row[4]).strip().casefold()].append((row, amount))
    for project in projects:
        records = groups.get(project["id"].strip().casefold(), [])
        investment = is_investment(project["id"])
        known = bool(records) or investment
        total = sum((amount for _, amount in records), Decimal(0))
        operated = sum(
            (
                amount
                for row, amount in records
                if to_datetime(row[6]).date() <= timezone.localdate()
            ),
            Decimal(0),
        )
        invoices = sum(
            (
                amount
                for r, amount in records
                if str(r[0]).strip().casefold() in INVOICE_STATUSES
            ),
            Decimal(0),
        )
        collected = sum(
            (
                amount
                for r, amount in records
                if str(r[0]).strip().casefold()
                in {"collected", "collected factoring"}
            ),
            Decimal(0),
        )
        margins = [
            (
                amount,
                sold_percent(r[8] if len(r) > 8 else None, fractional=True),
            )
            for r, amount in records
        ]
        priced = [
            (amount, margin) for amount, margin in margins if margin is not None
        ]
        weight = sum((amount for amount, _ in priced), Decimal(0))
        sold = (
            round(
                float(
                    sum(
                        (
                            amount * Decimal(str(margin))
                            for amount, margin in priced
                        ),
                        Decimal(0),
                    )
                    / weight
                ),
                2,
            )
            if weight
            else None
        )
        revenue = round(float(total), 2) if known else None
        cost = project.get("cost")
        actual = (
            round((revenue - cost) / revenue * 100, 2)
            if revenue and cost is not None
            else None
        )
        project.update(
            {
                "bookings": revenue,
                "operated_revenue": round(float(operated), 2)
                if known
                else None,
                "invoiced": round(float(invoices), 2) if known else None,
                "collected": round(float(collected), 2) if known else None,
                "revenue": revenue,
                "sold_margin": sold,
                "sold_partial": len(priced) < len(records),
                "margin": actual,
                "gross_profit": round(revenue - cost, 2)
                if revenue is not None and cost is not None
                else None,
                "deviation_pp": round(actual - sold, 2)
                if actual is not None and sold is not None
                else None,
                "margin_provisional": not project.get("complete", False),
                "investment": investment,
            }
        )

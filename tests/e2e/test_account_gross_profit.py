"""Gross Profit shares the period, loss handling and missing costs of margin."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import HISTORY, PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize(
    "revenue,cost,profit,margin",
    [
        (100, 150, "-$50", "-50%"),
        (0, 20, "-$20", "Pendiente"),
        (100, None, "Pendiente", "Pendiente"),
    ],
)
def test_gross_profit_preserves_losses_and_missing_cost(
    portal, served, revenue, cost, profit, margin
):
    portal.route(
        HISTORY,
        lambda route: reply(
            route,
            {
                "period": {"start": "2026-01-01", "end": "2026-01-31"},
                "months": [
                    {
                        "month": "2026-01",
                        "revenue": revenue,
                        "cost": cost,
                        "partial": cost is None,
                        "pending": [],
                    }
                ],
                "projects": [],
                "pending": [],
                "sources": ["DataRevenue", "Clockify"],
                "cutoff": "2026-12-21",
            },
        ),
    )
    portal.goto(
        portal.base + PAGE + "&periodo=rango&desde=2026-01-01&hasta=2026-01-31"
    )
    expect(portal.locator("#account-finance-gross_profit")).to_have_text(profit)
    expect(portal.locator("#account-finance-margin")).to_have_text(margin)
    expect(portal.locator(".financial-cards > article")).to_have_count(5)
    if cost is not None:
        expect(
            portal.locator('[data-finance="gross_profit"]')
        ).to_have_attribute("data-tone", "bad")

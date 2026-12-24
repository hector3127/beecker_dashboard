"""Inclusive Excel horizons stay aligned with .000 and fit small screens."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import HISTORY, PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_financial_horizons_follow_investment_scope(portal, served, width):
    rows = [
        {
            "month": f"2026-{month:02d}",
            "revenue": 100,
            "cost": 40,
            "payroll": 30,
            "zero_cost": 10,
            "payroll_partial": False,
            "zero_partial": False,
            "payroll_pending": [],
            "zero_pending": [],
            "common_pending": [],
        }
        for month in range(1, 13)
    ]
    portal.route(
        HISTORY,
        lambda route: reply(
            route,
            {
                "period": {"start": "2026-01-01", "end": "2026-12-31"},
                "months": rows,
                "projects": [],
                "pending": [],
                "sources": ["DataRevenue", "Clockify"],
                "cutoff": "2026-12-21",
            },
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    cards = portal.get_by_role("group", name="LTM, NTM y Forward")
    expect(cards.locator("article")).to_have_count(3)
    ltm = cards.locator(".account-horizon-ltm")
    expect(ltm.get_by_text("Ene 2026 – Dic 2026", exact=True)).to_be_visible()
    expect(ltm.locator('[data-metric="gross_profit"]')).to_have_text("$720")
    expect(ltm.locator('[data-metric="margin"]')).to_have_text("60%")
    expect(
        cards.locator(".account-horizon-ntm").get_by_text("Datos parciales")
    ).to_be_visible()
    expect(
        cards.locator(".account-horizon-forward").get_by_text("Datos parciales")
    ).to_be_visible()
    portal.get_by_label("Incluir inversión .000", exact=True).uncheck()
    expect(ltm.locator('[data-metric="gross_profit"]')).to_have_text("$840")
    expect(ltm.locator('[data-metric="margin"]')).to_have_text("70%")
    expect(ltm.locator('[data-metric="zero_applied"]')).to_have_text("$0")
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )
    assert not cards.locator("[style]").count()

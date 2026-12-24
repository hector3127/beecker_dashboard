"""Readable monthly values on hover, keyboard focus and missing data."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import HISTORY, PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_monthly_tooltip_shows_exact_amounts_and_keyboard_access(
    portal, served, width
):
    rows = [
        {
            "month": "2026-08",
            "revenue": 1000,
            "cost": 474.12,
            "payroll": 400,
            "zero_cost": 74.12,
            "payroll_partial": False,
            "zero_partial": False,
            "common_pending": [],
            "payroll_pending": [],
            "zero_pending": [],
        },
        {
            "month": "2026-09",
            "revenue": 500,
            "cost": 300,
            "payroll": 300,
            "zero_cost": None,
            "payroll_partial": False,
            "zero_partial": True,
            "common_pending": [],
            "payroll_pending": [],
            "zero_pending": ["Falta inversión"],
        },
    ]
    portal.route(
        HISTORY,
        lambda route: reply(
            route,
            {
                "period": {"start": "2026-08-01", "end": "2026-09-30"},
                "months": rows,
                "projects": [],
                "pending": [],
                "sources": ["Clockify"],
                "cutoff": "2026-12-21",
            },
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    targets = portal.locator(".account-history-hit")
    targets.first.hover()
    tooltip = portal.get_by_role("tooltip")
    expect(tooltip).to_be_visible()
    expect(tooltip.get_by_text("Ago 2026", exact=True)).to_be_visible()
    expect(tooltip.get_by_text("Operations", exact=True)).to_be_visible()
    expect(
        tooltip.get_by_text("Customer Service Cost", exact=True)
    ).to_be_visible()
    expect(tooltip.get_by_text("Gross Profit", exact=True)).to_be_visible()
    expect(tooltip.get_by_text("Gross Margin (%)", exact=True)).to_be_visible()
    expect(tooltip.get_by_text("$74.12", exact=True)).to_have_count(2)
    expect(tooltip.get_by_text("$400.00", exact=True)).to_be_visible()
    expect(tooltip.get_by_text("$474.12", exact=True)).to_be_visible()
    targets.nth(1).focus()
    expect(tooltip.get_by_text("Sep 2026", exact=True)).to_be_visible()
    expect(tooltip.get_by_text("Pendiente", exact=True)).to_have_count(2)
    expect(tooltip.get_by_text("Datos parciales", exact=True)).to_be_visible()
    targets.nth(1).press("Escape")
    expect(tooltip).to_be_hidden()
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )

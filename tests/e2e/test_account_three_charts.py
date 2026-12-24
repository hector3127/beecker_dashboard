"""Three monthly charts separate cost components, profit and percentage."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import HISTORY, PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_separate_charts_keep_values_stacks_gaps_and_scope(
    portal, served, width
):
    rows = []
    for month, revenue, payroll, zero in [
        (1, 100, 40, 20),
        (2, 10, 30, -5),
        (3, None, None, None),
    ]:
        rows.append(
            {
                "month": f"2026-{month:02d}",
                "revenue": revenue,
                "payroll": payroll,
                "zero_cost": zero,
                "cost": payroll + zero if payroll is not None else None,
                "payroll_partial": payroll is None,
                "zero_partial": zero is None,
                "payroll_pending": [],
                "zero_pending": [],
                "common_pending": [],
            }
        )
    portal.route(
        HISTORY,
        lambda route: reply(
            route,
            {
                "period": {"start": "2026-01-01", "end": "2026-03-31"},
                "months": rows,
                "projects": [],
                "pending": [],
                "sources": ["DataRevenue", "Clockify"],
                "cutoff": "2026-03-21",
            },
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    charts = portal.locator(".account-history-charts")
    expect(charts.locator("svg[role=img]")).to_have_count(3)
    costs = charts.locator('[data-chart="costs"]')
    profit = charts.locator('[data-chart="profit"]')
    margin = charts.locator('[data-chart="margin"]')
    expect(costs.locator(".account-history-bar-revenue")).to_have_count(2)
    expect(costs.locator(".account-history-bar-cost")).to_have_count(2)
    zero = costs.locator(".account-history-bar-zero")
    expect(zero.nth(0)).to_have_attribute("data-base", "40")
    expect(zero.nth(0)).to_have_attribute("data-value", "20")
    expect(zero.nth(1)).to_have_attribute("data-base", "0")
    expect(zero.nth(1)).to_have_attribute("data-value", "-5")
    expect(profit.locator(".account-history-bar-profit")).to_have_attribute(
        "data-value", "40"
    )
    expect(profit.locator(".account-history-bar-loss")).to_have_attribute(
        "data-value", "-15"
    )
    expect(margin.locator(".account-history-point")).to_have_count(2)
    expect(margin.locator(".account-history-point title").nth(1)).to_have_text(
        "Feb · Gross Margin (%): -150%"
    )
    for panel in [costs, profit, margin]:
        expect(panel.locator(".account-history-missing")).to_have_count(1)
        panel.locator(".account-history-hit").nth(2).focus()
        expect(panel.get_by_role("tooltip")).to_contain_text("Pendiente")
        panel.locator(".account-history-hit").nth(2).press("Escape")
    expect(charts.locator(".account-history-baseline")).to_have_count(3)
    assert charts.evaluate(
        "node => node.nextElementSibling.classList.contains('account-horizons')"
    )
    portal.get_by_label("Incluir inversión .000", exact=True).uncheck()
    expect(profit.locator(".account-history-bar-profit")).to_have_attribute(
        "data-value", "60"
    )
    expect(profit.locator(".account-history-bar-loss")).to_have_attribute(
        "data-value", "-20"
    )
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )

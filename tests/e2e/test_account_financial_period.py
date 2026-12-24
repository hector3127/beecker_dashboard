"""The account date form, API requests, cards and table share one range."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_account_date_form_applies_same_exact_range_to_cards_and_history(
    portal, served, width
):
    requests = []

    def history(route):
        requests.append(route.request.url)
        reply(
            route,
            {
                "period": {"start": "2026-10-10", "end": "2026-11-20"},
                "months": [
                    {
                        "month": "2026-10",
                        "revenue": 100,
                        "cost": 40,
                        "margin": 60,
                        "partial": False,
                        "pending": [],
                    },
                    {
                        "month": "2026-11",
                        "revenue": 300,
                        "cost": 60,
                        "margin": 80,
                        "partial": False,
                        "pending": [],
                    },
                ],
                "projects": [],
                "sources": ["DataRevenue", "Clockify"],
                "pending": [],
                "cutoff": "2026-12-21",
            },
        )

    portal.route("**/api/v1/screens/cuenta/historia-financiera/**", history)
    portal.set_viewport_size({"width": width, "height": 1000})
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.goto(portal.base + PAGE)
    start = portal.locator('.financial-period-form input[name="desde"]')
    end = portal.locator('.financial-period-form input[name="hasta"]')
    expect(start).to_have_attribute("min", "2026-01-01")
    expect(end).to_have_attribute("min", "2026-01-01")
    start.fill("2025-12-31")
    assert not start.evaluate("node=>node.validity.valid")
    start.fill("2026-10-10")
    end.fill("2026-11-20")
    portal.get_by_role("button", name="Aplicar periodo", exact=True).click()
    expect(start).to_have_value("2026-10-10")
    expect(end).to_have_value("2026-11-20")
    expect(portal.locator("#account-finance-revenue")).to_have_text("$400")
    expect(portal.locator("#account-finance-cost")).to_have_text("$100")
    expect(portal.locator("#account-finance-margin")).to_have_text("75%")
    expect(
        portal.get_by_role(
            "heading",
            name="Rentabilidad mensual · 10/10/2026 – 20/11/2026",
            exact=True,
        )
    ).to_be_visible()
    portal.get_by_text("Desglose mensual", exact=True).click()
    table = portal.get_by_role(
        "table",
        name=(
            "Estado de resultados mensual de la cuenta · "
            "10/10/2026 – 20/11/2026"
        ),
        exact=True,
    )
    expect(table.get_by_role("columnheader")).to_have_count(3)
    expect(table.get_by_role("columnheader", name="Oct 2026")).to_be_visible()
    expect(table.get_by_role("columnheader", name="Nov 2026")).to_be_visible()
    assert "desde=2026-10-10" in requests[-1]
    assert "hasta=2026-11-20" in requests[-1]
    assert not portal.evaluate(
        "document.documentElement.scrollWidth>innerWidth+1"
    )
    assert not errors


def test_next_year_keeps_pending_cost_and_uses_correct_month_labels(
    portal, served
):
    portal.route(
        "**/api/v1/screens/cuenta/historia-financiera/**",
        lambda route: reply(
            route,
            {
                "period": {"start": "2027-01-01", "end": "2027-01-31"},
                "months": [
                    {
                        "month": "2027-01",
                        "revenue": 500,
                        "cost": None,
                        "margin": None,
                        "partial": True,
                        "pending": ["Costo pendiente"],
                    }
                ],
                "projects": [],
                "sources": ["DataRevenue"],
                "pending": [],
                "cutoff": "2026-12-21",
            },
        ),
    )
    portal.goto(
        portal.base + PAGE + "&periodo=rango&desde=2027-01-01&hasta=2027-01-31"
    )
    expect(portal.locator("#account-finance-revenue")).to_have_text("$500*")
    expect(portal.locator("#account-finance-cost")).to_have_text("Pendiente")
    expect(portal.locator("#account-finance-gross_profit")).to_have_text("Pendiente")
    expect(portal.locator("#account-finance-margin")).to_have_text("Pendiente")
    portal.get_by_text("Desglose mensual", exact=True).click()
    expect(portal.get_by_role("columnheader", name="Ene 2027")).to_be_visible()

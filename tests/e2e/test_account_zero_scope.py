"""One .000 switch updates every financial view without another read."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import HISTORY, PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


def test_missing_zero_stays_pending_instead_of_zero_until_explicitly_excluded(
    portal, served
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
                        "revenue": 100,
                        "cost": 40,
                        "payroll": 40,
                        "zero_cost": None,
                        "payroll_partial": False,
                        "zero_partial": True,
                        "payroll_pending": [],
                        "zero_pending": ["Falta vínculo .000"],
                        "common_pending": [],
                    }
                ],
                "projects": [],
                "pending": [],
                "sources": ["Clockify"],
                "cutoff": "2026-12-21",
            },
        ),
    )
    portal.goto(
        portal.base + PAGE + "&periodo=rango&desde=2026-01-01&hasta=2026-01-31"
    )
    control = portal.get_by_role(
        "checkbox", name="Incluir inversión .000", exact=True
    )
    expect(portal.locator("#account-finance-cost")).to_have_text("$40*")
    portal.get_by_text("Desglose mensual", exact=True).click()
    table = portal.get_by_role(
        "table",
        name=(
            "Estado de resultados mensual de la cuenta · "
            "01/01/2026 – 31/01/2026"
        ),
        exact=True,
    )
    applied = table.get_by_role("row").filter(
        has=portal.get_by_role(
            "rowheader", name="Customer Service Cost aplicado", exact=True
        )
    )
    expect(applied.get_by_text("Pendiente", exact=True)).to_be_visible()
    expect(portal.locator(".account-history-bar-zero")).to_have_count(0)
    control.uncheck()
    expect(applied.get_by_text("$0", exact=True)).to_be_visible()
    expect(portal.locator("#account-finance-cost")).to_have_text("$40")
    available = table.get_by_role("row").filter(
        has=portal.get_by_role(
            "rowheader", name="Customer Service Cost", exact=True
        )
    )
    expect(available.get_by_text("Pendiente", exact=True)).to_be_visible()


@pytest.mark.parametrize("width", [1450, 390])
def test_zero_switch_updates_cards_graph_table_and_preserves_payroll(
    portal, served, width
):
    rows = [
        {
            "month": "2026-01",
            "revenue": 100,
            "cost": 60,
            "payroll": 40,
            "zero_cost": 20,
        },
        {
            "month": "2026-02",
            "revenue": 100,
            "cost": 80,
            "payroll": 50,
            "zero_cost": 30,
        },
    ]
    for row in rows:
        row.update(
            partial=False,
            pending=[],
            payroll_partial=False,
            zero_partial=False,
            payroll_pending=[],
            zero_pending=[],
            common_pending=[],
            zero_commercial=0,
            zero_product=0,
            zero_investment=row["zero_cost"],
            zero_unclassified=0,
        )
    requests = []

    def response(route):
        requests.append(route.request.url)
        reply(
            route,
            {
                "months": rows,
                "period": {"start": "2026-01-01", "end": "2026-02-28"},
                "projects": [],
                "pending": [],
                "sources": ["Clockify", "DataRevenue"],
                "cutoff": "2026-12-21",
            },
        )

    portal.route(HISTORY, response)
    portal.set_viewport_size({"width": width, "height": 1000})
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.goto(
        portal.base + PAGE + "&periodo=rango&desde=2026-01-01&hasta=2026-02-28"
    )
    control = portal.get_by_role(
        "checkbox", name="Incluir inversión .000", exact=True
    )
    expect(control).to_be_checked()
    expect(portal.locator("#account-finance-cost")).to_have_text("$140")
    expect(portal.locator("#account-finance-margin")).to_have_text("30%")
    expect(portal.locator("#account-finance-gross_profit")).to_have_text("$60")
    portal.get_by_text("Desglose mensual", exact=True).click()
    table = portal.get_by_role(
        "table",
        name=(
            "Estado de resultados mensual de la cuenta · "
            "01/01/2026 – 28/02/2026"
        ),
        exact=True,
    )
    applied = table.get_by_role("row").filter(
        has=portal.get_by_role(
            "rowheader", name="Customer Service Cost aplicado", exact=True
        )
    )
    expect(applied.get_by_text("$20", exact=True)).to_be_visible()
    expect(applied.get_by_text("$30", exact=True)).to_be_visible()
    assert portal.locator(
        ".account-history-bar-zero title"
    ).all_text_contents() == [
        "Ene · Customer Service Cost aplicado: $20",
        "Feb · Customer Service Cost aplicado: $30",
    ]
    control.uncheck()
    expect(portal.locator("#account-finance-cost")).to_have_text("$90")
    expect(portal.locator("#account-finance-margin")).to_have_text("55%")
    expect(portal.locator("#account-finance-gross_profit")).to_have_text("$110")
    expect(table).to_be_visible()
    expect(applied.get_by_text("$0", exact=True)).to_have_count(2)
    payroll = table.get_by_role("row").filter(
        has=portal.get_by_role("rowheader", name="Operations", exact=True)
    )
    expect(payroll.get_by_text("$40", exact=True)).to_be_visible()
    expect(payroll.get_by_text("$50", exact=True)).to_be_visible()
    assert all(
        "$0" in title
        for title in portal.locator(
            ".account-history-bar-zero title"
        ).all_text_contents()
    )
    control.check()
    expect(portal.locator("#account-finance-cost")).to_have_text("$140")
    expect(portal.locator("#account-finance-collections")).to_have_text("80%")
    assert len(requests) == 1
    assert not portal.evaluate(
        "document.documentElement.scrollWidth>innerWidth+1"
    )
    assert not errors

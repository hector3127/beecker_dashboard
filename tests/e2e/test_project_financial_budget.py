"""Automatic financial source read, unavailable budgets and no manual form."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_ixs_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_ixs_executive import project_detail as project_detail
from tests.portal.test_project_financial_budget import ROW, source

pytestmark = pytest.mark.django_db(transaction=True)


def mock_cost(portal, *, complete=True):
    portal.route(
        "**/screens/proyectos/AMK.008/costo-consumido/",
        lambda route: route.fulfill(
            json={
                "data": {
                    "ok": True,
                    "cost": 1234.56,
                    "currency": "USD",
                    "complete": complete,
                },
                "meta": {},
            }
        ),
    )


@pytest.mark.parametrize("width", [1450, 390])
def test_no_manual_capture_and_live_source_read(portal, ixs, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    row = ROW.copy()
    row[4] = "AMK.008"
    source(row, budget_column=False)
    mock_cost(portal)
    portal.goto(portal.base + "/proyectos/AMK.008/")
    panel = portal.locator("#ixs-financial-budget")
    expect(panel).to_contain_text(
        "Finanzas no incluye un presupuesto de costo en USD"
    )
    expect(panel.locator("button")).to_have_count(0)
    expect(panel.locator("input")).to_have_count(0)
    expect(
        panel.locator(".project-finance-fact").last.locator("strong")
    ).to_have_text("—")
    source([*row, 1000.25])
    portal.reload()
    expect(panel).to_contain_text("Presupuesto excedido en 23%")
    expect(panel).to_contain_text("-$234")
    source([*row, 2000.25])
    portal.reload()
    expect(panel).to_contain_text("$766")
    expect(panel).to_contain_text("Dentro del presupuesto de Finanzas")
    expect(panel.locator("button")).to_have_count(0)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    output = Path("outputs/project-financial-budget-20261130")
    output.mkdir(parents=True, exist_ok=True)
    panel.locator("..").screenshot(
        path=str(output / f"finance-source-{width}.png")
    )


def test_partial_cost_never_shows_a_favorable_balance(portal, ixs):
    row = ROW.copy()
    row[4] = "AMK.008"
    source([*row, 2000.25])
    mock_cost(portal, complete=False)
    portal.goto(portal.base + "/proyectos/AMK.008/")
    panel = portal.locator("#ixs-financial-budget")
    expect(panel).to_contain_text("Costo parcial")
    expect(panel).to_contain_text("Saldo pendiente")
    expect(panel).not_to_contain_text("Dentro del presupuesto")

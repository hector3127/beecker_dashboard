"""Operational source evidence fits the existing account/project shells."""

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_profitability_front import install_sources

pytestmark = pytest.mark.django_db(transaction=True)


def plan_route(portal, *, duplicate=False):
    """Only source read responses are mocked; rendering uses actual modules."""
    data = {
        "available": True,
        "source": {
            "available": True,
            "revision": 1,
            "url": "https://docs.google.com/spreadsheets/d/example/edit",
        },
        "projects": [
            {
                "id": "AMK.004_CR",
                "revision": 1,
                "pending": duplicate,
                "reason": "Project ID repetido: confirmar la fila oficial."
                if duplicate
                else "",
                "baseline_approved": None,
                "values": None
                if duplicate
                else {
                    "name": "Data Retrieve",
                    "budget_hours": 1006,
                    "burn_hours": 24,
                    "balance_hours": 982,
                    "investment_ops_hours": 0,
                    "investment_commercial_hours": None,
                    "investment_product_hours": 0,
                },
                "rows": [{"row": 78, "issues": []}, {"row": 137, "issues": []}]
                if duplicate
                else [{"row": 142, "issues": []}],
            }
        ],
    }
    portal.route(
        "**/api/v1/profitability/operational-estimates/**",
        lambda route: route.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )


@pytest.mark.parametrize("width", [1450, 390])
def test_operational_reference_on_account_and_project(portal, settings, width):
    settings.CSP_ENFORCE = True
    install_sources(portal)
    plan_route(portal)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(
        portal.base
        + "/operativa/cuentas/estado/?nombre=Aramark&periodo=anio&anio=2026"
    )
    panel = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Estimación operativa", exact=True
        )
    )
    expect(panel).to_contain_text("1,006 h")
    expect(panel).to_contain_text("Fila 142 · revisión 1")
    row = panel.locator("tbody tr")
    expect(row.locator("td").nth(4)).to_have_text("0 h")
    expect(row.locator("td").nth(5)).to_have_text("Pendiente")
    expect(
        panel.get_by_role("link", name="Abrir hoja de origen")
    ).to_have_attribute("rel", "noopener noreferrer")
    portal.get_by_role("link", name="Ver proyecto").click()
    expect(panel).to_contain_text("1,006 h")
    expect(panel).to_contain_text("Presupuesto original aprobado por confirmar")
    expect(
        portal.get_by_text("Costo operativo estimado", exact=True)
    ).to_be_visible()
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    shots = Path("tmp/operational-estimates-20261208")
    shots.mkdir(parents=True, exist_ok=True)
    portal.screenshot(path=str(shots / f"project-{width}.png"), full_page=True)
    assert not errors


def test_duplicate_does_not_show_a_chosen_or_summed_budget(portal):
    install_sources(portal)
    plan_route(portal, duplicate=True)
    portal.goto(
        portal.base
        + "/operativa/cuentas/proyecto/?nombre=Aramark&id=AMK.004_CR"
        + "&periodo=anio&anio=2026"
    )
    panel = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Estimación operativa", exact=True
        )
    )
    expect(panel).to_contain_text("Filas 78, 137")
    expect(panel).to_contain_text("Project ID repetido")
    expect(panel.locator("tbody tr td").nth(1)).to_have_text("Pendiente")
    expect(panel).not_to_contain_text("1,006 h")

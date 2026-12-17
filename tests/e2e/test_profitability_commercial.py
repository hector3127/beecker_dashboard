"""Sparse commercial evidence remains separate from recognized revenue."""

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_profitability_front import install_sources

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_commercial_reference_does_not_fill_missing_sales_or_multiply_hours(
    portal, settings, width
):
    settings.CSP_ENFORCE = True
    install_sources(portal)
    data = {
        "available": True,
        "source": {
            "available": True,
            "revision": 1,
            "url": "https://docs.google.com/spreadsheets/d/example/edit",
        },
        "comparison": {
            "revenue": None,
            "hours": None,
            "cost": None,
            "margin": 65,
            "complete": False,
        },
        "opportunities": [
            {
                "name": "OP-1 <img>",
                "official_id": None,
                "project_ids": ["AMK.004_CR"],
                "reported_margin": 65,
                "reported_hours_values": [168],
                "row_count": 12,
                "rows": [{"row": n} for n in range(2, 14)],
                "reasons": ["Confirmar si las horas son mensuales o totales."],
            }
        ],
    }
    portal.route(
        "**/api/v1/profitability/commercial/**",
        lambda r: r.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(
        portal.base
        + "/operativa/cuentas/proyecto/?nombre=Aramark&id=AMK.004_CR"
    )
    panel = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Referencia comercial", exact=True
        )
    )
    expect(panel).to_contain_text("168 h")
    expect(panel).not_to_contain_text("2,016 h")
    expect(
        panel.get_by_role("cell", name="OP-1 <img>", exact=True)
    ).to_be_visible()
    expect(panel.locator("img")).to_have_count(0)
    panel.get_by_text("Ver origen y pendientes", exact=True).click()
    expect(panel).to_contain_text("Filas de DataRevenue: 2, 3, 4")
    statement = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Estado de resultados", exact=True
        )
    )
    margin = statement.locator("tbody tr").filter(
        has=portal.get_by_role("rowheader", name="Margen bruto", exact=True)
    )
    expect(margin.locator("td").first).to_have_text("65%*")
    revenue = statement.locator("tbody tr").filter(
        has=portal.get_by_role("rowheader", name="Revenue", exact=True)
    )
    expect(revenue.locator("td").first).to_have_text("Pendiente")
    assert not errors
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    out = Path("tmp/commercial-reference-20261208")
    out.mkdir(parents=True, exist_ok=True)
    portal.screenshot(path=str(out / f"project-{width}.png"), full_page=True)


def test_unlinked_commercial_project_remains_explicit(portal):
    install_sources(portal)
    data = {
        "available": True,
        "source": {"revision": 1},
        "opportunities": [],
        "comparison": {"margin": None},
    }
    portal.route(
        "**/api/v1/profitability/commercial/**",
        lambda r: r.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )
    portal.goto(
        portal.base
        + "/operativa/cuentas/proyecto/?nombre=Aramark&id=AMK.004_CR"
    )
    panel = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Referencia comercial", exact=True
        )
    )
    expect(panel).to_contain_text("Sin vínculo exacto")


def test_commercial_reference_survives_missing_execution_data(portal):
    install_sources(portal)
    for path in ("costs/summary", "profitability/project-workforce"):
        portal.route(
            f"**/api/v1/{path}/**",
            lambda r: r.fulfill(
                content_type="application/json",
                body=json.dumps(
                    {"data": {"available": False, "projects": []}, "meta": {}}
                ),
            ),
        )
    data = {
        "available": True,
        "source": {"revision": 1},
        "comparison": {"margin": 65, "complete": False},
        "opportunities": [
            {
                "name": "OP-1",
                "project_ids": ["AMK.004_CR"],
                "reported_margin": 65,
                "reported_hours_values": [168],
                "rows": [],
                "row_count": 1,
                "reasons": [],
            }
        ],
    }
    portal.route(
        "**/api/v1/profitability/commercial/**",
        lambda r: r.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )
    portal.goto(
        portal.base
        + "/operativa/cuentas/proyecto/?nombre=Aramark&id=AMK.004_CR"
    )
    expect(
        portal.get_by_role("heading", name="Referencia comercial", exact=True)
    ).to_be_visible()
    statement = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Estado de resultados", exact=True
        )
    )
    costs = statement.locator("tbody tr").filter(
        has=portal.get_by_role(
            "rowheader", name="Costo financiero disponible", exact=True
        )
    )
    expect(costs.locator("td").nth(1)).to_have_text("Pendiente")

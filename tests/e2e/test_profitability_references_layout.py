"""Long source references remain readable without inventing totals."""

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_profitability_front import install_sources

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_long_references_search_pages_and_evidence(portal, settings, width):
    settings.CSP_ENFORCE = True
    install_sources(portal)
    data = {
        "available": True,
        "source": {"revision": 2},
        "opportunities": [
            {
                "name": f"HEI-MX-AER-{i:03}",
                "project_ids": ["AER.MCC.001", "AER.MCC.004"],
                "reported_margin": 47,
                "reported_hours_values": [24, 51, 168, 193, 208, 246, 336],
                "row_count": 21,
                "rows": [{"row": n} for n in range(2, 23)],
                "reasons": [
                    "Confirmar si las horas son totales o mensuales.",
                    "La venta no se reparte entre proyectos sin aprobación.",
                ],
            }
            for i in range(1, 13)
        ],
    }
    portal.route(
        "**/api/v1/profitability/commercial/**",
        lambda r: r.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )
    portal.route(
        "**/api/v1/profitability/operational-estimates/**",
        lambda r: r.fulfill(
            content_type="application/json",
            body=json.dumps(
                {"data": {"available": True, "projects": []}, "meta": {}}
            ),
        ),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/cuentas/estado/?nombre=Aramark")
    commercial = portal.locator(".profit-commercial-reference")
    expect(commercial.locator("tbody tr")).to_have_count(8)
    expect(commercial).to_contain_text("7 valores por confirmar")
    expect(commercial).not_to_contain_text("1,226 h")
    commercial.get_by_role("button", name="Página siguiente").click()
    expect(commercial.locator("tbody tr")).to_have_count(4)
    expect(commercial).to_contain_text("HEI-MX-AER-012")
    search = commercial.get_by_role("searchbox")
    search.fill("HEI-MX-AER-001")
    expect(commercial.locator("tbody tr")).to_have_count(1)
    disclosure = commercial.get_by_text("Ver origen y pendientes", exact=True)
    disclosure.focus()
    portal.keyboard.press("Enter")
    expect(
        commercial.get_by_text("Filas de DataRevenue:", exact=False)
    ).to_be_visible()
    expect(commercial.get_by_text("336 h", exact=True)).to_be_visible()
    expect(commercial).to_contain_text("totales o mensuales")
    assert commercial.locator(".profit-commercial-grid").evaluate(
        "el => el.scrollWidth <= el.clientWidth + 1"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    operative = portal.locator(".profit-operative-reference")
    operative.get_by_text("Ver qué falta", exact=True).click()
    expect(operative).to_contain_text("Sin coincidencia única")
    expect(portal.locator(".profit-investment-panel")).to_contain_text(
        "Clasificación pendiente"
    )
    search.fill("no-existe")
    expect(commercial.get_by_text("Sin resultados", exact=True)).to_be_visible()
    search.fill("")
    expect(commercial.locator("tbody tr")).to_have_count(8)
    assert not errors
    shots = Path("outputs/gera-review-20261209")
    shots.mkdir(parents=True, exist_ok=True)
    commercial.get_by_role("heading", name="Referencia comercial").click()
    commercial.screenshot(path=str(shots / f"references-{width}.png"))
    operative.screenshot(path=str(shots / f"operative-empty-{width}.png"))
    portal.locator(".profit-investment-panel").screenshot(
        path=str(shots / f"investment-{width}.png")
    )

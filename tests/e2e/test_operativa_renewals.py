"""Resumen operativo de renovación con filtros y diseño adaptable."""

import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_renewal_summary_filters_and_layout(portal, datos, client, width):
    data = client.get("/api/v1/screens/operativa/").json()["data"]
    rows = [
        dict(
            id="AER.TEST.001",
            name="Proyecto uno",
            service="AER",
            status="Activo",
            renewal_days=12,
            finish="30/11/26",
            budget=100,
            burn=95,
            progress=95,
            fte=2,
            manager="DM",
            health="En Riesgo",
            reason="Por renovar",
        ),
        dict(
            id="AER.TEST.002",
            name="Proyecto dos",
            service="AER",
            status="Activo",
            renewal_days=60,
            finish="2027-01-20",
            budget=900,
            burn=505,
            progress=56.1,
            fte=3,
            manager="DM",
            health="A tiempo",
            reason="",
        ),
    ]
    data.update(
        loading=False,
        consumption_pending=False,
        portfolio_unavailable=False,
        source_errors=[],
        error="",
        block_error="",
        pending_blocks=[],
        billing_fresh=True,
        managers=[
            dict(
                name="DM",
                slug="dm",
                initials="DM",
                in_progress=2,
                paused=0,
                health=dict(on_time=1, at_risk=1, critical=0),
                shares=dict(on_time=50, at_risk=50, critical=0),
                investment=dict(ready=True, operational=0, commercial=0),
            )
        ],
        investment_projects={},
        project_details=rows,
    )
    data["options"]["services"] = ["AER", "T&M", "RaaS"]
    data["summary"].update(in_progress=2, paused=0)

    def answer(route):
        result = json.loads(json.dumps(data))
        service = parse_qs(urlparse(route.request.url).query).get(
            "servicio", [""]
        )[0]
        result["filters"]["service"] = service
        route.fulfill(
            content_type="application/json",
            body=json.dumps({"data": result, "meta": {}}),
        )

    portal.route("**/api/v1/screens/operativa/**", answer)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/?servicio=AER")
    expect(portal.locator("#ops-metric-renewals")).to_contain_text("1")
    expect(portal.locator("#ops-metric-fte")).to_contain_text("5")
    expect(portal.locator("#ops-metric-budget")).to_contain_text("1,00 h")
    expect(portal.locator("#ops-metric-budget .ops-value")).to_have_attribute(
        "title", "1,000 horas"
    )
    expect(portal.locator("#ops-metric-etc")).to_contain_text("400,00 h")
    expect(portal.locator(".ops-portfolio-advance>b")).to_have_text("60%")
    expect(portal.locator("#ops-health-title")).to_have_text(
        "Avance del portafolio"
    )
    expect(portal.locator("#ops-health")).not_to_contain_text("Salud general")
    expect(portal.locator("#ops-health")).not_to_contain_text(
        "Distribución por servicio"
    )
    expect(portal.locator("#ops-health")).not_to_contain_text(
        "Distribución de proyectos por estado"
    )
    expect(portal.locator("#ops-health .ops-health-figure")).to_have_count(0)
    expect(portal.locator(".ops-renewals-table tbody tr")).to_have_count(1)
    expect(portal.locator(".ops-renewal-due")).to_have_text("En 12 días")
    expect(portal.locator(".ops-renewal-progress progress")).to_have_attribute(
        "value", "95"
    )
    expect(portal.locator(".ops-advance-hours")).to_have_count(0)
    expect(portal.locator(".ops-portfolio-advance>progress")).to_be_visible()
    expect(portal.locator(".ops-portfolio-advance")).not_to_contain_text(
        "Consumidas"
    )
    expect(portal.locator(".ops-portfolio-advance")).not_to_contain_text(
        "Presupuesto"
    )
    assert portal.locator("#ops-health").evaluate(
        "e=>e.scrollWidth<=e.clientWidth+1"
    )
    expect(portal.locator("#ops-investment-operational")).to_have_count(0)
    expect(portal.locator("#ops-metric-paused")).to_have_count(0)
    expect(portal.locator(".dm-card")).to_contain_text("Próximos a renovar")
    expect(portal.locator(".dm-card")).not_to_contain_text("Suspendidos")
    expect(portal.locator(".dm-card")).not_to_contain_text("En tiempo")
    expect(portal.locator(".dm-card .dm-bar")).to_have_count(0)
    expect(portal.locator(".dm-card .dm-counts")).to_have_count(0)
    expect(portal.locator(".dm-card .m2")).to_have_count(2)
    expect(portal.locator(".dm-card .m2").nth(0)).to_contain_text(
        "Proyectos en ejecución"
    )
    expect(portal.locator(".dm-card .m2").nth(1).locator("b")).to_have_text("1")
    expect(portal.locator(".ops-banner-title p")).to_have_count(0)
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert portal.locator(".ops-primary-metrics").evaluate(
        "e=>e.scrollWidth<=e.clientWidth+1"
    )
    folder = Path("tmp/design/operativa-renewals")
    folder.mkdir(parents=True, exist_ok=True)
    portal.screenshot(
        path=str(folder / f"operativa-{width}.png"), full_page=True
    )
    portal.locator("#ops-health").screenshot(
        path=str(folder / f"progress-{width}.png")
    )
    picker = portal.locator("label:has(#ops-service) + details")
    picker.locator("summary").click()
    picker.get_by_role("button", name="RaaS", exact=True).click()
    expect(portal.locator("#ops-investment-operational")).to_be_visible()
    expect(portal.locator("#ops-metric-paused")).to_be_visible()
    expect(portal.locator(".dm-card")).to_contain_text("No aplica")
    expect(portal.locator(".dm-card .dm-investment")).to_be_visible()
    picker.locator("summary").click()
    picker.get_by_role("button", name="Todos los servicios", exact=True).click()
    expect(portal.locator(".dm-card .m2").nth(1).locator("b")).to_have_text("1")
    expect(portal.locator(".dm-card")).not_to_contain_text("Suspendidos")
    folder = Path("tmp/design/operativa-managers")
    folder.mkdir(parents=True, exist_ok=True)
    portal.locator("#ops-managers").screenshot(
        path=str(folder / f"managers-{width}.png")
    )
    assert errors == []

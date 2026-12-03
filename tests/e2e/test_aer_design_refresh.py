"""AER/TYM usan el lenguaje visual de proyectos sin cambiar sus datos."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import watch
from tests.e2e.test_project_detail_entry import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("service", ["AER", "TYM"])
@pytest.mark.parametrize("width", [1450, 390])
def test_project_overview_and_panorama_are_consistent(
    portal, project_detail, monkeypatch, service, width
):
    _, data = project_detail
    pid = f"{service}.001"
    data["proyecto"].update(id=pid, servicio=service)
    data["kpis"]["consumoPct"] = 140
    monkeypatch.setattr(
        "apps.portal.api.project_detail.get_available_filters",
        lambda: {
            "proyectos": [{"id": pid, "servicio": service, "nombre": "Prueba"}]
        },
    )
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + f"/proyectos/{pid}/")
    expect(
        portal.get_by_role("heading", name="Panorama del proyecto")
    ).to_be_visible()
    tiles = portal.locator(".aer-exec-top .aer-semantic-kpi")
    expect(tiles).to_have_count(6)
    budget = tiles.filter(has_text="Presupuesto consumido")
    expect(budget.locator(".value")).to_have_text("140%")
    expect(budget).to_have_attribute("data-tone", "red")
    assert (
        budget.evaluate("e=>getComputedStyle(e).backgroundColor")
        == "rgb(255, 242, 245)"
    )
    expect(budget.locator("progress")).to_have_count(0)
    expect(portal.locator(".aer-critical-first")).to_contain_text(
        "Riesgos críticos"
    )
    trigger = portal.get_by_label(
        "Información de Presupuesto consumido", exact=True
    )
    trigger.click()
    tip = trigger.locator("..").get_by_role("tooltip")
    expect(tip).to_be_visible()
    box = tip.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= width
    out = Path("tmp/aer-refresh")
    out.mkdir(exist_ok=True)
    portal.screenshot(
        path=str(out / f"{service}-{width}-tooltip.png"), full_page=True
    )
    portal.keyboard.press("Escape")
    expect(tip).not_to_be_visible()
    out = Path("tmp/aer-refresh")
    out.mkdir(exist_ok=True)
    portal.screenshot(
        path=str(out / f"{service}-{width}-executive.png"), full_page=True
    )
    for name, heading, count in [
        ("Planeación", "Panorama de planeación", 8),
        ("Esfuerzo", "Panorama de esfuerzo", 4),
        ("Riesgos", "Panorama de riesgos", 6),
        ("Recursos", "Panorama de recursos", 5),
    ]:
        portal.locator(".aer-tabs").get_by_role(
            "button", name=name, exact=True
        ).click()
        expect(portal.get_by_role("heading", name=heading)).to_be_visible()
        expect(portal.locator(".aer-panorama .aer-semantic-kpi")).to_have_count(
            count
        )
        assert portal.evaluate(
            "document.documentElement.scrollWidth <= innerWidth + 1"
        )
        portal.screenshot(
            path=str(out / f"{service}-{width}-{name}.png"), full_page=True
        )
    assert not problems

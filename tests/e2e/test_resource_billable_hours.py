"""Matriz mensual y registros de la persona, escritorio y móvil."""

from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import watch
from tests.e2e.test_facturabilidad import facturability  # noqa: F401
from tests.portal.test_resource_billable_hours import hours  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.usefixtures("facturability", "hours")
@pytest.mark.parametrize("width", [1450, 390])
def test_monthly_hours_open_person_records(portal, width, monkeypatch):
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 24)
    )
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(
        portal.base + "/operativa/facturabilidad/recurso/?mes=2026-11&ventana=3"
    )
    original_url = portal.url
    portal.locator("#resource-history").get_by_role(
        "button", name="Ana", exact=True
    ).click()
    expect(portal.get_by_role("dialog")).to_be_visible()
    expect(portal.get_by_role("dialog").locator("tbody tr")).to_have_count(2)
    assert portal.url == original_url
    portal.keyboard.press("Escape")
    expect(portal.get_by_role("dialog")).to_have_count(0)
    toggle = portal.get_by_role("switch", name="Mostrar horas facturables")
    toggle.focus()
    portal.keyboard.press("Space")
    expect(toggle).to_be_checked()
    table = portal.locator("#resource-history")
    expect(table.locator(".eva-column-trigger").first).to_be_visible()
    ana = table.locator(
        "tbody tr", has=portal.get_by_role("button", name="Ana", exact=True)
    )
    expect(ana).to_contain_text("1.50")
    ana.get_by_role("button", name="Ana", exact=True).click()
    dialog = portal.get_by_role("dialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("tbody tr")).to_have_count(2)
    expect(dialog).to_contain_text("No facturable")
    expect(dialog.locator("thead")).to_contain_text("ID Proyecto")
    expect(dialog.locator("thead")).not_to_contain_text("Delivery Manager")
    expect(dialog.locator("thead")).not_to_contain_text("Capacidad disponible")
    dialog.get_by_label("Vista del desglose").select_option("records")
    expect(dialog.locator("tbody tr")).to_have_count(3)
    expect(dialog).to_contain_text("Validación <script>")
    expect(dialog.locator("footer strong")).to_contain_text("2.5 h")
    dialog.get_by_label("Buscar en los registros", exact=True).fill(
        "No coincide"
    )
    expect(dialog.locator("tbody tr")).to_have_count(0)
    dialog.get_by_label("Buscar en los registros", exact=True).fill("")
    dialog.get_by_label("Mes de registros").select_option("2026-10")
    expect(dialog.get_by_role("status")).to_contain_text(
        "No hay una sincronización"
    )
    dialog.get_by_label("Mes de registros").select_option("2026-11")
    expect(dialog.locator("tbody tr")).to_have_count(3)
    dialog.get_by_label("Vista del desglose").select_option("matrix")
    expect(dialog.locator("tbody tr")).to_have_count(2)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    Path("tmp/resource-hours").mkdir(exist_ok=True)
    portal.screenshot(path=f"tmp/resource-hours/{width}.png", full_page=True)
    portal.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(ana.get_by_role("button", name="Ana", exact=True)).to_be_focused()
    portal.screenshot(
        path=f"tmp/resource-hours/{width}-table.png", full_page=True
    )
    assert not problems

@pytest.mark.usefixtures("facturability", "hours")
@pytest.mark.parametrize("width", [1450, 390])
def test_resource_roles_and_concise_copy(portal, width, monkeypatch):
    monkeypatch.setattr("django.utils.timezone.localdate", lambda: date(2026, 11, 24))
    portal.route(
        "**/screens/facturabilidad/recurso/registros/?*",
        lambda route: route.fulfill(json={"data": {
            "available": True, "rows": [], "days": ["2026-11-20"],
            "matrix": [{"nombre": "Ana", "rol": "Dev", "banda": "B2",
                        "idProyecto": "AMK.008", "facturable": "Facturable",
                        "total": 2, "daily": {"2026-11-20": 2}}],
        }, "meta": {}}),
    )
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/facturabilidad/recurso/?mes=2026-11&vista=horas")
    table = portal.locator("#resource-history")
    ana = table.locator("tbody tr", has=portal.get_by_role("button", name="Ana", exact=True))
    expect(ana.locator(".rol")).to_have_text("DEV")
    expect(portal.locator("body")).not_to_contain_text("Misma lógica que GSE")
    expect(portal.locator("body")).not_to_contain_text("Los porcentajes conservan sus reglas históricas")
    table.get_by_role("button", name="Ana", exact=True).click()
    dialog = portal.get_by_role("dialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("tbody tr").first).to_contain_text("DEV")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert not problems

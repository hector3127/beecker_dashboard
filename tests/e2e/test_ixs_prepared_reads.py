"""Manual IXS tabs render projections and persist native edits through API."""

import pytest
from playwright.sync_api import expect

from apps.daily import ixs_rpc
from apps.portal.api import project_detail as api
from apps.portal.services import ixs_project_results as prepared
from apps.portal.services.aer_source_actions import mirror
from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_project_detail_entry import project_detail as project_detail
from tests.portal.test_ixs_project_prepared import ixs_sources as ixs_sources

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_prepared_manual_tabs_and_save_reload(
    portal,
    project_detail,
    ixs,
    ixs_sources,
    monkeypatch,
    fixed_day,
    enforced_csp,
    width,
):
    repo = ixs_sources
    for name, rows in repo.sheets.items():
        for row in rows[1:]:
            for i, value in enumerate(row):
                if value == "GPO.007":
                    row[i] = "AMK.008"
        mirror(name, repo.read_values(name))
    assert prepared.prepare(projects=["AMK.008"])["ok"]
    monkeypatch.setattr(
        api,
        "resources_dashboard",
        lambda pid: ixs_rpc.execute_sheet("ixsRecursosLeer", (pid,)),
    )
    monkeypatch.setattr(
        api,
        "planning_dashboard",
        lambda pid: ixs_rpc.execute_sheet("ixsPlanLeer", (pid,)),
    )
    monkeypatch.setattr(
        api,
        "get_ixs_panel",
        lambda *args: {"ok": True, "items": [], "allItems": []},
    )
    native_calculate = prepared.calculate

    def no_calculation(*args, **kwargs):
        raise AssertionError("Expected prepared IXS reads")

    monkeypatch.setattr(prepared, "calculate", no_calculation)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/AMK.008/")
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Cliente", exact=True
    ).click()
    expect(portal.locator(".aer-client-shell")).to_be_visible()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    portal.get_by_role("button", name="+ Agregar hito", exact=True).click()
    form = portal.locator("#ixs-plan-form")
    form.locator('[name="actividad"]').fill("Hito persistido en la base")
    form.locator('[name="fecha"]').fill("2026-12-01")
    monkeypatch.setattr(prepared, "calculate", native_calculate)
    form.get_by_role("button", name="Guardar", exact=True).click()
    expect(portal.locator("#ixs-plan-modal")).to_have_count(0)
    expect(portal.locator("#ixs-tab-contenido")).to_contain_text(
        "Hito persistido en la base"
    )
    portal.reload()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator("#ixs-tab-contenido")).to_contain_text(
        "Hito persistido en la base"
    )
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Cliente", exact=True
    ).click()
    portal.get_by_role("button", name="＋ Agregar contacto").click()
    portal.locator("#acc-nom").fill("Contacto persistido")
    portal.get_by_role("button", name="Guardar contacto").click()
    expect(portal.locator("#aer-modal-back")).to_have_count(0)
    expect(portal.locator(".aer-client-directory")).to_contain_text(
        "Contacto persistido"
    )
    portal.reload()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Cliente", exact=True
    ).click()
    expect(portal.locator(".aer-client-directory")).to_contain_text(
        "Contacto persistido"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    assert not errors

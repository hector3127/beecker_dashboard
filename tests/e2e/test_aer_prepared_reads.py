"""AER renders prepared data and saves through the native mirrored writer."""

import pytest
from playwright.sync_api import expect

from apps.aer import rpc
from apps.portal.api import project_detail as api
from apps.portal.services import aer_project_results as prepared
from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_project_detail_entry import project_detail as project_detail
from tests.portal.test_aer_project_prepared import aer_sources as aer_sources

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_prepared_aer_and_manual_plan_save(
    portal,
    project_detail,
    aer_sources,
    monkeypatch,
    enforced_csp,
    fixed_day,
    width,
):
    assert prepared.prepare(projects=["AER.001"])["ok"]
    monkeypatch.setattr(
        api,
        "aer_dashboard",
        lambda pid: rpc.execute("getDashboardAERTYMProyecto", (pid,)),
    )
    native_calculate = prepared.calculate

    def no_calculation(*args, **kwargs):
        raise AssertionError("Expected prepared dashboard")

    monkeypatch.setattr(prepared, "calculate", no_calculation)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/AER.001/")
    expect(portal.locator(".aer-exec-view")).to_be_visible()
    portal.locator(".aer-tabs").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator(".aer-plan-dashboard")).to_be_visible()
    portal.get_by_role("button", name="+ Actividad / Hito", exact=True).click()
    portal.locator("#ap-act").fill("Actividad persistida")
    monkeypatch.setattr(prepared, "calculate", native_calculate)
    portal.locator("#aer-modal-back").get_by_role(
        "button", name="Guardar cambios", exact=True
    ).click()
    expect(portal.locator("#aer-modal-back")).to_have_count(0)
    expect(portal.locator(".aer-plan-dashboard")).to_contain_text(
        "Actividad persistida"
    )
    portal.reload()
    portal.locator(".aer-tabs").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator(".aer-plan-dashboard")).to_contain_text(
        "Actividad persistida"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    assert not errors

"""Azure and RAID render prepared data; progress survives a real API save."""

import pytest
from playwright.sync_api import expect

from apps.azure_devops import rpc as azure_rpc
from apps.daily import ixs_rpc
from apps.daily.ixs_rpc import list_raid as native_raid
from apps.portal.api import project_detail as api
from apps.portal.services import project_azure_results as prepared
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_project_detail_entry import project_detail as project_detail
from tests.portal.test_project_azure_prepared import (
    azure_sources as azure_sources,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_azure_prepared_progress_and_raid_reload(
    portal,
    project_detail,
    ixs,
    azure_sources,
    monkeypatch,
    enforced_csp,
    width,
):
    data, _ = ixs
    data["proyecto"]["id"] = "GPO.007"
    monkeypatch.setattr(
        api,
        "get_available_filters",
        lambda: {
            "proyectos": [
                {"id": "GPO.007", "nombre": "Proyecto RAID", "servicio": "IXB"}
            ],
            "clientes": ["ACME"],
        },
    )
    monkeypatch.setattr(api, "get_project_raid", azure_rpc.get_project_raid)
    monkeypatch.setattr(api, "get_ixs_panel", ixs_rpc.get_ixs_panel)
    monkeypatch.setattr(ixs_rpc, "list_raid", native_raid)
    assert prepared.prepare(projects=["GPO.007"])["ok"]
    native = prepared.calculate
    monkeypatch.setattr(
        prepared,
        "calculate",
        lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("Expected prepared reads")
        ),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/GPO.007/")
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Azure DevOps", exact=True
    ).click()
    portal.locator("#ixs-azure-wi-collapse > summary").click()
    expect(portal.locator("#wi-row-104")).to_be_attached()
    monkeypatch.setattr(prepared, "calculate", native)
    with portal.expect_response(
        "**/screens/work-items/104/avance/"
    ) as response:
        portal.locator("#wi-row-104 td:nth-child(5) input").evaluate(
            "input=>{input.value='77';"
            "input.dispatchEvent(new Event('change',{bubbles:true}));}"
        )
    assert response.value.json()["data"]["ok"]
    portal.reload()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Azure DevOps", exact=True
    ).click()
    portal.locator("#ixs-azure-wi-collapse > summary").click()
    expect(portal.locator("#wi-row-104 td:nth-child(5) input")).to_have_value(
        "77"
    )
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Gestión RAID", exact=True
    ).click()
    expect(portal.locator("#ixs-raid-tabla")).to_be_visible()
    expect(portal.locator("#ixs-raid-tabla")).to_contain_text(
        "Riesgo de retraso"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    assert not errors

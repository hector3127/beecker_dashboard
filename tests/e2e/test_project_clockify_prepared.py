"""Project Clockify panels use real API reads of published DB sections."""

from unittest.mock import Mock

import pytest
from playwright.sync_api import expect

from apps.portal.api import project_detail as api
from apps.portal.services import project_clockify_results as sections
from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_project_detail_entry import project_detail as project_detail
from tests.portal.test_project_clockify_prepared import (
    project_sources,  # noqa: F401
)

pytestmark = pytest.mark.django_db(transaction=True)
READS = {
    name: getattr(api, name)
    for name in (
        "tasks_dashboard",
        "clockify_range",
        "stages_dashboard",
        "records_dashboard",
    )
}


@pytest.mark.parametrize("width", [1450, 390])
def test_clockify_sections_render_from_prepared_api(
    portal,
    ixs,
    project_sources,  # noqa: F811
    enforced_csp,
    monkeypatch,
    width,
):
    data, _ = ixs
    data["proyecto"]["id"] = "RAS.001"
    monkeypatch.setattr(
        api,
        "get_available_filters",
        lambda: {
            "proyectos": [
                {"id": "RAS.001", "servicio": "RaaS", "nombre": "Cliente"}
            ],
            "clientes": ["Todos los clientes"],
        },
    )
    for name, source in READS.items():
        monkeypatch.setattr(api, name, source)
    sections.prepare(projects=["RAS.001"])
    records = sections.read("entries", "RAS.001")["registros"]
    assert records
    monkeypatch.setattr(
        sections, "calculate", Mock(side_effect=AssertionError("Rebuild"))
    )
    errors, requests = [], []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.on("request", lambda request: requests.append(request.url))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/RAS.001/")
    expect(portal.locator("#ixs-tasks-content")).not_to_contain_text(
        "Consultando"
    )
    expect(portal.locator("#ixs-tasks-content")).not_to_contain_text(
        "No disponibles"
    )
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    expect(portal.locator(".ixs-effort-kpis6")).to_be_visible()
    portal.locator("#ixs-clock-desde").fill("2026-01-01")
    portal.locator("#ixs-clock-hasta").fill("2026-10-03")
    portal.locator("#ixs-registros-card").get_by_role(
        "button", name="Aplicar", exact=True
    ).click()
    expect(portal.locator("#ixs-registros-card")).to_contain_text(
        records[0]["descripcion"]
    )
    assert any("/RAS.001/tasks/" in url for url in requests)
    assert any("/RAS.001/registros/" in url for url in requests)
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

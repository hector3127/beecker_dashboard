"""Prepared monthly sources retain the resource view and role filters."""

from dataclasses import asdict

import pytest
from playwright.sync_api import expect

from apps.portal.services import operational_results as store
from apps.portal.services.facturability_loader import MonthSources
from tests.portal.test_views import facturable_gse

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_resource_view_reads_prepared_months_and_keeps_role_filter(
    portal, settings, monkeypatch, enforced_csp, width
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    data = facturable_gse(("Ana", "DEV", "AER", 84), ("Eva", "QA", "IXB", 42))
    with store.preparation_scope() as state:
        for month in ("2026-01", "2026-02"):
            store.stage(
                "facturability",
                {"month": month},
                asdict(MonthSources(month, data)),
            )
        store.publish(state, store.identity("executive")["source_revision"])

    def fail(*args, **kwargs):
        raise AssertionError("Prepared monthly sources must be read")

    monkeypatch.setattr(
        "apps.portal.services.facturability_loader.read_gse_month", fail
    )
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        fail,
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/operativa/facturabilidad/recurso/?mes=2026-02")
    expect(portal.locator("#resource-history")).to_contain_text("Ana")
    expect(portal.locator("#resource-history")).to_contain_text("Eva")
    expect(portal.locator(".eva-column-trigger").first).to_be_visible()
    portal.locator(".mf .rf summary").click()
    for checkbox in portal.locator('input[name="rol"]').all():
        checkbox.uncheck()
    portal.locator('input[name="rol"][value="QA"]').check()
    portal.get_by_role("button", name="Aplicar", exact=True).click()
    portal.wait_for_url("**roles=1*")
    expect(portal.locator("#resource-history")).to_contain_text("Eva")
    expect(portal.locator("#resource-history")).not_to_contain_text("Ana")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

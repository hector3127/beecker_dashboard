"""Native Operations and DM interfaces read prepared scoped page contexts."""

import pytest
from playwright.sync_api import expect

from apps.portal import views
from apps.portal.services import operational_pages as pages
from tests.portal.test_operational_pages import prepared_sources  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_operations_prepared_page_keeps_service_filter_and_csp(
    portal,
    prepared_sources,  # noqa: F811
    enforced_csp,
    monkeypatch,
    width,
):
    assert pages.prepare_pages()["ok"]
    monkeypatch.setattr(
        pages,
        "_compose",
        lambda *args: pytest.fail("Prepared service page must be read"),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/operativa/")
    expect(portal.locator("#ops-managers")).to_contain_text("Laura")
    portal.goto(portal.base + "/operativa/?servicio=AER")
    expect(portal.locator("#ops-service")).to_have_value("AER")
    expect(portal.locator("#ops-managers")).to_contain_text("Laura")
    expect(portal.locator("#ops-alerts")).not_to_contain_text(
        "Información parcial"
    )
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors


@pytest.mark.parametrize("width", [1450, 390])
def test_prepared_manager_keeps_months_and_csv(
    portal,
    prepared_sources,  # noqa: F811
    enforced_csp,
    monkeypatch,
    width,
):
    assert pages.prepare_pages()["ok"]
    monkeypatch.setattr(
        views,
        "_dm_base",
        lambda *args: pytest.fail("Prepared manager base must be read"),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/operativa/delivery-manager/laura/?nombre=Laura")
    expect(portal.locator("#dm-table")).to_contain_text("AER.003")
    expect(portal.locator("#dm-monthly")).to_contain_text("Nov 2026")
    with portal.expect_download() as download:
        portal.locator("#dm-project-export").click()
    assert download.value.suggested_filename.endswith(".csv")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

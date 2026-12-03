"""Account overview keeps readable responsive layout and disclosures."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import PAGE
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 768, 390])
def test_overview_layout_and_tooltips(portal, served, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    expect(
        portal.locator(".account-hero .financial-period-form")
    ).to_be_visible()
    expect(portal.locator(".financial-period-form")).to_have_count(1)
    assert portal.locator(".account-period, #account-cutoff").count() == 0

    expect(portal.locator(".account-kpis .account-card")).to_have_count(4)
    expect(portal.locator("#account-total-consumption")).to_have_text("77%")
    alerts = portal.locator(".account-alert")
    expect(alerts.first).to_contain_text("Alfa")
    expect(alerts.nth(1)).to_contain_text("Beta")
    info = portal.get_by_label("Información de Consumo de horas", exact=True)
    info.focus()
    info.click()
    expect(info.locator("..")).to_have_attribute("open", "")
    info.press("Escape")
    expect(info.locator("..")).not_to_have_attribute("open", "")
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )

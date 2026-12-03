"""Column visibility survives reloads and preserves account drill-down."""

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_column_picker_and_persistence(portal, datos, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/ejecutiva/oportunidades/")
    table = portal.locator(".opportunity-results > .scroll > table")
    expect(table).to_be_visible()
    picker = portal.locator(".margin-column-picker")
    picker.locator("summary").click()
    picker.get_by_label("Revenue operado", exact=True).uncheck()
    picker.get_by_label("Cobrado", exact=True).uncheck()
    expect(table.locator(":scope > thead th").nth(2)).to_be_hidden()
    expect(table.locator(":scope > thead th").nth(4)).to_be_hidden()
    picker.locator("summary").press("Escape")
    table.locator(".account-group-toggle").first.click()
    row = table.locator("tr[data-opportunity]").first
    expect(row).to_be_visible()
    expect(row.locator(":scope > td").nth(2)).to_be_hidden()
    row.locator("[data-opportunity-toggle]").click()
    expect(
        table.locator(".opportunity-panel-row:visible").first.locator(
            ":scope > td"
        )
    ).to_have_attribute("colspan", "8")
    expect(
        table.locator(".opportunity-panel-row:visible table th").first
    ).to_be_visible()
    portal.reload()
    table = portal.locator(".opportunity-results > .scroll > table")
    expect(table.locator(":scope > thead th").nth(2)).to_be_hidden()
    picker = portal.locator(".margin-column-picker")
    picker.locator("summary").click()
    picker.get_by_role("button", name="Mostrar todas").click()
    expect(table.locator(":scope > thead th").nth(2)).to_be_visible()
    picker.locator("summary").press("Escape")
    expect(picker).not_to_have_attribute("open", "")
    assert not portal.evaluate(
        "document.documentElement.scrollWidth>innerWidth+1"
    )

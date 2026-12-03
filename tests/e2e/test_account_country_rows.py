"""Country expansion shares table columns and survives sorting/filtering."""

import pytest
from playwright.sync_api import expect

from tests.e2e.test_todas_cuentas import PAGE
from tests.e2e.test_todas_cuentas import accounts as accounts

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_country_rows_align_and_stay_with_group(
    portal, datos, monkeypatch, width
):
    def grouped(rows, groups):
        first = dict(rows[0], id=91, is_group=True, rows=[rows[1]])
        return [first, rows[2]]

    monkeypatch.setattr(
        "apps.portal.services.financial_groups.grouped_rows", grouped
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    child = portal.locator(".account-country-row")
    expect(child).to_be_hidden()
    portal.get_by_role("button", name="Ver países", exact=True).click()
    expect(child).to_be_visible()
    group_menu = portal.get_by_label("Acciones de Acme", exact=True)
    expect(group_menu).to_be_visible()
    assert (
        portal.locator("tr[data-name='Acme'] td").first.locator("a").count()
        == 0
    )
    child.get_by_label("Acciones de Beta", exact=True).click()
    expect(child.get_by_role("link", name="Abrir cuenta")).to_be_visible()
    expect(
        child.get_by_role("link", name="Ver detalle de costos")
    ).to_be_visible()
    child.get_by_label("Acciones de Beta", exact=True).press("Escape")
    expect(child.get_by_role("link", name="Ver costos →")).to_be_visible()
    parent = portal.locator("tr[data-name='Acme']")
    assert child.evaluate("e=>e.previousElementSibling.dataset.name") == "Acme"
    for index in range(8):
        a = parent.locator("td").nth(index).bounding_box()
        b = child.locator("td").nth(index).bounding_box()
        assert abs(a["x"] - b["x"]) < 1
    portal.get_by_role("button", name="Cuenta").click()
    assert child.evaluate("e=>e.previousElementSibling.dataset.name") == "Acme"
    portal.fill("#account-search", "Gamma")
    expect(child).to_be_hidden()
    portal.fill("#account-search", "")
    expect(child).to_be_visible()
    portal.get_by_role("button", name="Ocultar países", exact=True).click()
    expect(child).to_be_hidden()

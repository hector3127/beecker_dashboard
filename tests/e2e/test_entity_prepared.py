"""Account summary reads the DB projection; legacy consumption is isolated."""

from unittest.mock import Mock

import pytest
from playwright.sync_api import expect

from apps.portal.services import entity_prepared as entities
from tests.portal.test_entity_prepared import (  # noqa: F401
    local_sources,
    portfolio_stub,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_published_account_keeps_project_search_and_hours_link(
    portal,
    local_sources,  # noqa: F811
    enforced_csp,
    monkeypatch,
    width,
):
    portfolio_stub(monkeypatch)
    assert entities.prepare(clients=["ACME"], projects=[])["ok"]
    monkeypatch.setattr(
        entities, "_account", Mock(side_effect=AssertionError("Rebuild"))
    )
    # The legacy batch can write MPB. This test covers the migrated summary.
    monkeypatch.setattr(
        "apps.portal.services.account_screen.load_consumption",
        lambda *a: {"ok": True, "items": [], "next": 0, "total": 0},
    )
    monkeypatch.setattr(
        "apps.portal.services.account_profitability.load_account_profitability",
        lambda: {"accounts": []},
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/cuenta/acme/?nombre=ACME")
    expect(portal.locator("#account-content")).to_contain_text("AER.001")
    portal.locator("#account-search").fill("AER.001")
    expect(portal.locator("tr[data-project]:visible")).to_have_count(1)
    expect(
        portal.get_by_role("link", name="Ver horas por mes")
    ).to_have_attribute(
        "href",
        "/cuenta/acme/horas/?nombre=ACME&volver=/cuenta/acme/%3Fnombre%3DACME",
    )
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

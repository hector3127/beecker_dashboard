"""The real account batch endpoint renders DB burns and preserves MPB writes."""

import pytest
from playwright.sync_api import expect

from apps.datastore.models import SheetSnapshot
from apps.portal.services import account_batch_results as batches
from apps.portal.services import account_source_actions as writes
from apps.portal.services import entity_prepared as entities
from tests.portal.test_account_batches_prepared import (  # noqa: F401
    CLIENT,
    batch_source,
    live_repository,
    local_sources,
)
from tests.portal.test_entity_prepared import portfolio_stub

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_account_receives_prepared_batches_and_mirrors_closed_hours(
    portal,
    batch_source,  # noqa: F811
    enforced_csp,
    monkeypatch,
    width,
):
    rows, loader = batch_source
    portfolio_stub(monkeypatch)
    assert entities.prepare(clients=[CLIENT], projects=[])["ok"]
    assert batches.prepare(clients=[CLIENT])["ok"]
    loader.reset_mock()
    live = live_repository(rows)
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    monkeypatch.setattr(
        "apps.portal.services.account_profitability.load_account_profitability",
        lambda: {"accounts": []},
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/cuenta/batchaccount/?nombre=BatchAccount")
    expect(
        portal.locator('tr[data-project="AER.BAT.001"] .account-project-burn')
    ).to_have_text("5 h")
    expect(
        portal.locator('tr[data-project="TYM.BAT.002"] .account-project-burn')
    ).to_have_text("5 h")
    expect(
        portal.locator('tr[data-project="TYM.BAT.003"] .account-project-burn')
    ).to_have_text("7 h")
    assert SheetSnapshot.objects.get(name="MPB").rows[1][63] == 5
    loader.assert_not_called()
    portal.locator("#account-search").fill("AER.BAT.001")
    expect(portal.locator("tr[data-project]:visible")).to_have_count(1)
    expect(portal.get_by_role("link", name="Ver horas por mes")).to_be_visible()
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

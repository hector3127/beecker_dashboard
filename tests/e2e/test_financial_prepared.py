"""Margins render persisted cuts without rebuilding opportunities."""

import pytest
from playwright.sync_api import expect

from apps.portal.services import financial_results as store
from apps.portal.services import opportunity_profitability as opportunities

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_margins_use_published_results_and_keep_search(
    portal, datos, enforced_csp, settings, monkeypatch, width
):
    data = opportunities.build_opportunities()
    settings.FINANCIAL_PREPARED_ENABLED = True
    with store.preparation_scope() as state:
        state.snapshot = {
            "opportunities": data,
            "loaded_at": "2026-11-29T12:00:00-06:00",
            "query_errors": [],
        }
        store.publish(store.identity(), state)

    def unexpected(*args, **kwargs):
        raise AssertionError("Published opportunities must be read")

    monkeypatch.setattr(
        "apps.portal.services.margins_screen.build_opportunities", unexpected
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/ejecutiva/oportunidades/")
    expect(portal.locator("#opportunity-count")).to_have_text(
        "2 de 2 oportunidades"
    )
    portal.fill("#opportunity-search", "clínica")
    expect(portal.locator("#opportunity-count")).to_have_text(
        "1 de 2 oportunidades"
    )
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

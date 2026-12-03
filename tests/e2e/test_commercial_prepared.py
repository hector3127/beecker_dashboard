"""Executive commercial cards consume published summaries in a real browser."""

from copy import deepcopy
from unittest.mock import Mock

import pytest
from playwright.sync_api import expect

from apps.portal.services import commercial_prepared as prepared
from apps.portal.services import executive_commercial, financial_results
from apps.portal.services import operational_results as store
from apps.portal.services.executive_period import applied, parse
from tests.portal.test_commercial_prepared import (  # noqa: F401
    NOW,
    payload,
    sources,
)
from tests.portal.test_executive_api import OPERATIONS, SNAPSHOT

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_overview_reads_prepared_commercial_and_keeps_period(
    portal,
    sources,  # noqa: F811
    enforced_csp,
    monkeypatch,
    width,  # noqa: F811
):
    prepared.publish_rates(payload(), NOW)
    for period in (
        None,
        parse({"periodo": "mes", "anio": "2026", "mes": "11"}),
    ):
        with applied(period):
            assert prepared.prepare()["ok"]
            with financial_results.preparation_scope() as draft:
                draft.snapshot = deepcopy(SNAPSHOT)
                financial_results.publish(financial_results.identity(), draft)
            with store.preparation_scope() as draft:
                store.stage("executive_summary", {}, OPERATIONS)
                store.publish(draft, store.read_revision())
    monkeypatch.setattr(
        executive_commercial,
        "_calculate_summary",
        Mock(side_effect=AssertionError("Page must not rebuild commercial")),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/")
    expect(portal.locator("#commercial-won")).to_have_text("100")
    expect(portal.locator("#commercial-open")).to_have_text("600")
    expect(portal.locator("#commercial-delivery")).to_have_text("250")
    portal.goto(portal.base + "/?periodo=mes&anio=2026&mes=11")
    expect(portal.locator("#commercial-open")).to_have_text("100")
    expect(portal.locator("#commercial-delivery")).to_have_text("0")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

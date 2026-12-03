"""All five summary cards remain visible without exposing review controls."""

import json
import re

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
@pytest.mark.parametrize("deviation", [4, -4, None])
def test_five_cards_without_finance_review_permission(
    portal, datos, width, deviation
):
    summary = dict(
        complete=7,
        total=7,
        complete_pct=100,
        sold=58,
        actual=62,
        deviation=deviation,
        pending=0,
        pending_pct=0,
        sold_count=7,
        actual_count=7,
        deviation_count=7,
        basis="account_total",
        partial=False,
    )
    portal.route(
        re.compile(r"/api/v1/screens/margenes/(?:\?.*)?$"),
        lambda route: route.fulfill(
            content_type="application/json",
            body=json.dumps(
                {
                    "data": {
                        "summary": summary,
                        "opportunities": [],
                        "accounts": [],
                    },
                    "meta": {
                        "start": "2026-01-01",
                        "end": "2026-12-31",
                        "can_review": False,
                    },
                }
            ),
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/ejecutiva/oportunidades/")
    expect(portal.locator(".opportunity-metrics article")).to_have_count(5)
    expect(portal.locator(".metric-pending")).to_contain_text(
        "Pendientes de costo"
    )
    expect(portal.locator(".metric-pending strong")).to_have_text("0")
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )

    glossary = portal.locator("#margins > .margins-glossary")
    expect(glossary).to_be_visible()
    expect(glossary).not_to_have_attribute("open", "")
    container = portal.locator("#margins-content").bounding_box()
    box = glossary.bounding_box()
    assert abs(box["x"] - container["x"]) < 1
    assert abs(box["width"] - container["width"]) < 1
    glossary.locator("summary").focus()
    glossary.locator("summary").press("Enter")
    expect(glossary).to_have_attribute("open", "")
    expect(
        glossary.get_by_role("heading", name="Costos y márgenes")
    ).to_be_visible()
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )
    glossary.locator("summary").press("Enter")
    expect(glossary).not_to_have_attribute("open", "")

    nav = portal.get_by_role("navigation", name="Vista financiera")
    expect(nav.locator("[aria-current='page']")).to_have_text("Oportunidades")
    expect(
        nav.get_by_role("link", name="Proyectos", exact=True)
    ).to_be_visible()
    assert portal.locator("#opportunity-refresh").count() == 0

    controls = portal.locator(".margins-controls").bounding_box()
    metrics = portal.locator(".opportunity-metrics").bounding_box()
    results = portal.locator(".opportunity-results").bounding_box()
    gap_before = metrics["y"] - controls["y"] - controls["height"]
    gap_after = results["y"] - metrics["y"] - metrics["height"]
    assert abs(gap_before - 16) < 1
    assert abs(gap_after - 16) < 1

    sold = portal.locator(".opportunity-metrics article").nth(1)
    assert "metric-green" not in (sold.get_attribute("class") or "")
    state = portal.locator(".metric-deviation")
    expected = (
        "metric-state-good"
        if deviation and deviation > 0
        else "metric-state-bad"
        if deviation and deviation < 0
        else ""
    )
    if expected:
        expect(state).to_have_class(re.compile(expected))
    else:
        assert "metric-state-" not in (state.get_attribute("class") or "")

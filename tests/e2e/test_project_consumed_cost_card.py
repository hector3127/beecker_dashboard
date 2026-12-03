"""One project cost card, readable with missing data and at mobile width."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_ixs_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_ixs_executive import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_cost_card_matches_existing_tiles_without_overflow(portal, ixs, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.route(
        "**/screens/proyectos/AMK.008/costo-consumido/",
        lambda route: route.fulfill(
            json={
                "data": {
                    "ok": True,
                    "cost": 1234.56,
                    "currency": "USD",
                    "complete": True,
                    "cut": "2026-11-27T23:00:00-06:00",
                    "entryCount": 10,
                },
                "meta": {},
            }
        ),
    )
    portal.goto(portal.base + "/proyectos/AMK.008/")
    card = portal.locator("#ixs-consumed-cost")
    expect(card).to_have_count(0)
    expect(portal.locator(".ixs-exec-overview > .ixs-kpi")).to_have_count(7)
    help_button = portal.locator("#ixs-budget-hours").get_by_label(
        "Información de Presupuestadas"
    )
    help_button.focus()
    expect(
        portal.locator("#ixs-budget-hours").get_by_role("tooltip")
    ).to_be_visible()
    expect(
        portal.locator("#ixs-budget-hours").get_by_role("tooltip")
    ).to_contain_text("Operaciones")
    portal.keyboard.press("Escape")
    portal.get_by_role(
        "heading", name="Panorama del proyecto", exact=True
    ).click()
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    output = Path("outputs/project-consumed-cost-20261130")
    output.mkdir(parents=True, exist_ok=True)
    portal.locator(".ixs-exec-view > section").first.screenshot(
        path=str(output / f"overview-{width}.png")
    )


@pytest.mark.parametrize("cost", [80.25, None])
def test_incomplete_cost_is_not_a_complete_zero(portal, ixs, cost):
    portal.route(
        "**/screens/proyectos/AMK.008/costo-consumido/detalle/",
        lambda route: route.fulfill(
            json={
                "data": {
                    "ok": True,
                    "cost": cost,
                    "currency": "USD",
                    "complete": False,
                    "missingHours": 3,
                    "hours": 3,
                    "breakdown": {"rows": []},
                },
                "meta": {},
            }
        ),
    )
    portal.goto(portal.base + "/proyectos/AMK.008/")
    portal.get_by_role(
        "button", name="Ver desglose del costo consumido"
    ).click()
    dialog = portal.get_by_role("dialog")
    expect(dialog.locator(".pcd-warning")).to_contain_text("Costo parcial")
    expect(dialog.locator(".pcd-fact").first).to_contain_text(
        "$80 USD" if cost is not None else "Pendiente USD"
    )
    expect(dialog.locator(".pcd-fact").last).to_contain_text("3 h")

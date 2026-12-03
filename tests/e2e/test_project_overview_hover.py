"""Detalles de tiempo y pendientes sin subtitulos en las tarjetas."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_ixs_executive import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_dates_and_stage_counts_open_from_card_hover_and_info_control(
    portal,
    ixs,
    width,
):
    data, _ = ixs
    data["hitosFuente"] = "Azure"
    data["hitosHistoricos"] = [
        {
            "nombre": "Deployment",
            "fechaInicioPlan": "2026-07-01",
            "fechaFinPlan": "2026-07-15",
        }
    ]
    data["proyecto"].update(
        calendarioActual={"finish": "2026-11-27", "stages": []},
        cierreAzure={
            "quality": {
                "available": True,
                "pending": 34,
                "cut": "2026-11-27",
                "stages": [
                    {"name": "Discovery", "overduePending": 0},
                    {"name": "Development", "overduePending": 0},
                    {"name": "Deployment", "overduePending": 34},
                ],
            }
        },
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/AMK.008/")
    for selector, value, details in (
        (
            "#ixs-time-deviation",
            "+135 d",
            (
                "Original: 15/07/2026",
                "Fin de Deployment: 27/11/2026",
            ),
        ),
        (
            "#ixs-overdue-pending",
            "34",
            (
                "Discovery: 0",
                "Development: 0",
                "Deployment: 34",
            ),
        ),
    ):
        portal.get_by_role(
            "heading", name="Panorama del proyecto", exact=True
        ).hover()
        card = portal.locator(selector)
        tip = card.get_by_role("tooltip")
        expect(card.locator(".desc")).to_have_count(0)
        expect(card.locator(".value")).to_have_text(value)
        expect(tip).to_be_hidden()
        card.locator(".value").hover()
        expect(tip).to_be_visible()
        for detail in details:
            expect(tip).to_contain_text(detail)
        assert (
            tip.locator("p").evaluate("e => getComputedStyle(e).whiteSpace")
            == "pre-line"
        )
        assert tip.bounding_box()["x"] >= 0
        portal.keyboard.press("Escape")
        expect(tip).to_be_hidden()
        portal.get_by_role(
            "heading", name="Panorama del proyecto", exact=True
        ).hover()
        trigger = card.locator(".exec-kpi-info > summary")
        trigger.focus()
        portal.keyboard.press("Enter")
        expect(tip).to_be_visible()
        portal.keyboard.press("Escape")
        expect(tip).to_be_hidden()
        trigger.click()
        expect(tip).to_be_visible()
        portal.keyboard.press("Escape")
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    output = Path("outputs/project-overview-hover-20261130")
    output.mkdir(parents=True, exist_ok=True)
    portal.locator(".ixs-exec-view > section").first.screenshot(
        path=str(output / f"overview-{width}.png"),
    )


def test_unknown_dates_and_quality_stay_pending_inside_help(portal, ixs):
    data, _ = ixs
    data["planOriginal"] = {"finish": ""}
    data["hitosFuente"] = "Azure"
    data["hitosHistoricos"] = []
    data["proyecto"].update(
        calendarioActual={"finish": "2026-12-23", "stages": []},
        cierreAzure={"quality": {"available": False}},
    )
    portal.goto(portal.base + "/proyectos/AMK.008/")
    time = portal.locator("#ixs-time-deviation")
    expect(time.locator(".value")).to_have_text("—")
    time.locator(".value").hover()
    expect(time.get_by_role("tooltip")).to_contain_text("Sin plan original")
    expect(time.get_by_role("tooltip")).to_contain_text("23/12/2026")
    quality = portal.locator("#ixs-overdue-pending")
    expect(quality.locator(".value")).to_have_text("—")
    quality.locator(".value").hover()
    expect(quality.get_by_role("tooltip")).to_contain_text(
        "Sin conteo confirmado de Azure",
    )

"""Cost audit opens on demand with records, keyboard and mobile layout."""

import copy
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_ixs_executive import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def cost_detail(portal, ixs):
    result = {
        "ok": True,
        "cost": 90,
        "currency": "USD",
        "complete": True,
        "hours": 6,
        "missingHours": 0,
        "entryCount": 3,
        "cut": "2026-11-27T23:00:00-06:00",
        "breakdown": {
            "version": 1,
            "rows": [
                {
                    "person": "Ana Pérez",
                    "month": "2026-01",
                    "band": "C2",
                    "bandMonth": "Ene 2026",
                    "rate": 10,
                    "rateSource": "Bandas/rol",
                    "billableHours": 2,
                    "nonBillableHours": 1,
                    "hours": 3,
                    "missingHours": 0,
                    "cost": 30,
                    "missingReason": "",
                    "entries": [
                        {
                            "id": "entry-1",
                            "date": "2026-01-02",
                            "hours": 2,
                            "billable": True,
                            "cost": 20,
                            "task": "Discovery",
                            "description": (
                                '<img src=x onerror="window.costInjected=true">'
                            ),
                            "tags": ["S1"],
                        },
                        {
                            "id": "entry-2",
                            "date": "2026-01-03",
                            "hours": 1,
                            "billable": False,
                            "cost": 10,
                            "task": "Discovery",
                            "description": "Revisión",
                            "tags": [],
                        },
                    ],
                },
                {
                    "person": "Ana Pérez",
                    "month": "2026-02",
                    "band": "C3",
                    "bandMonth": "Feb 2026",
                    "rate": 20,
                    "rateSource": "CrossMargen",
                    "billableHours": 0,
                    "nonBillableHours": 3,
                    "hours": 3,
                    "missingHours": 0,
                    "cost": 60,
                    "missingReason": "",
                    "entries": [
                        {
                            "id": "entry-3",
                            "date": "2026-02-02",
                            "hours": 3,
                            "billable": False,
                            "cost": 60,
                            "task": "Development",
                            "description": "Pruebas",
                            "tags": [],
                        },
                    ],
                },
            ],
        },
    }
    reads = []
    portal.route(
        "**/screens/proyectos/AMK.008/costo-consumido/",
        lambda route: route.fulfill(
            json={
                "data": {
                    key: value
                    for key, value in result.items()
                    if key != "breakdown"
                },
                "meta": {},
            }
        ),
    )

    def load(route):
        reads.append(route.request.url)
        route.fulfill(json={"data": copy.deepcopy(result), "meta": {}})

    portal.route("**/costo-consumido/detalle/", load)
    return result, reads


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_cost_click_opens_person_month_details_and_scoped_records(
    portal,
    cost_detail,
    width,
):
    _, reads = cost_detail
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/AMK.008/")
    trigger = portal.get_by_role(
        "button", name="Ver desglose del costo consumido"
    )
    expect(trigger).to_have_text("Consultar costo por persona")
    assert reads == []
    trigger.click()
    dialog = portal.get_by_role("dialog", name="Desglose del costo consumido")
    expect(dialog).to_be_visible()
    expect(dialog.locator(".pcd-note")).to_have_count(0)
    info = dialog.get_by_label("Cómo se calcula el costo", exact=True)
    info.focus()
    expect(dialog.get_by_role("tooltip")).to_be_visible()
    portal.keyboard.press("Escape")
    expect(dialog.get_by_role("tooltip")).not_to_be_visible()
    expect(dialog).to_be_visible()
    expect(dialog.locator(".pcd-fact").first).to_contain_text("$90")
    expect(
        dialog.locator(".pcd-table > tbody > tr:not(.pcd-expanded)")
    ).to_have_count(2)
    expect(dialog.get_by_label("Banda C2", exact=True)).to_be_visible()
    expect(dialog).to_contain_text("CrossMargen")
    if width == 390:
        assert dialog.locator(
            ".pcd-table > tbody > tr:not(.pcd-expanded)"
        ).first.evaluate(
            "row => [...row.cells].every(cell => "
            "cell.getBoundingClientRect().right <= "
            "row.getBoundingClientRect().right+1)"
        )
    expect(dialog.locator("tfoot")).to_contain_text("$90 USD")
    button = dialog.get_by_role(
        "button", name="Ver registros de Ana Pérez, ene 2026"
    )
    button.click()
    expect(button).to_have_attribute("aria-expanded", "true")
    record_table = dialog.locator(".pcd-records")
    expect(record_table).to_contain_text("entry-1")
    expect(record_table).to_contain_text("No facturable")
    expect(record_table).to_contain_text("<img src=x")
    expect(dialog.locator("img")).to_have_count(0)
    assert portal.evaluate("window.costInjected") is None
    assert len(reads) == 1
    if width == 390:
        table = dialog.locator(".pcd-table")
        assert table.evaluate(
            "e=>e.getBoundingClientRect().right<=e.closest('dialog').getBoundingClientRect().right"
        )
        for value_cell in (
            table.locator("tbody > tr:not(.pcd-expanded)")
            .first.locator(":scope > td")
            .all()
        ):
            expect(value_cell).to_be_visible()
        assert table.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    output = Path("outputs/project-cost-breakdown-20261130")
    output.mkdir(parents=True, exist_ok=True)
    dialog.screenshot(path=str(output / f"dialog-{width}.png"))
    portal.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(trigger).to_be_focused()


def test_partial_cost_keeps_missing_hours_visible_instead_of_zero(
    portal, cost_detail
):
    result, _ = cost_detail
    result.update(cost=None, complete=False, missingHours=6)
    for row in result["breakdown"]["rows"]:
        row.update(
            rate=None, cost=None, missingReason="Sin banda o tarifa de costo"
        )
    portal.goto(portal.base + "/proyectos/AMK.008/")
    portal.get_by_role(
        "button", name="Ver desglose del costo consumido"
    ).click()
    dialog = portal.get_by_role("dialog")
    expect(dialog.locator(".pcd-warning")).to_contain_text("Costo parcial")
    expect(dialog.locator(".pcd-fact").first).to_contain_text("Pendiente")
    expect(dialog.locator(".pcd-fact").last).to_contain_text("6 h")
    expect(dialog.locator("tfoot")).to_contain_text("Pendiente USD")


def test_failed_detail_can_retry_and_closed_dialog_ignores_late_response(
    portal, cost_detail
):
    result, _ = cost_detail
    held = []
    portal.route(
        "**/costo-consumido/detalle/", lambda route: held.append(route)
    )
    portal.goto(portal.base + "/proyectos/AMK.008/")
    portal.get_by_role(
        "button", name="Ver desglose del costo consumido"
    ).click()
    dialog = portal.get_by_role("dialog")
    expect(dialog).to_contain_text("Consultando desglose")
    held.pop().fulfill(
        json={"data": {"ok": False, "error": "Corte pendiente"}, "meta": {}}
    )
    expect(dialog).to_contain_text("Corte pendiente")
    dialog.get_by_role("button", name="Reintentar").click()
    expect(dialog).to_contain_text("Consultando desglose")
    dialog.get_by_role("button", name="Cerrar", exact=True).click()
    expect(dialog).to_have_count(0)
    held.pop().fulfill(json={"data": result, "meta": {}})
    expect(
        portal.get_by_role("button", name="Ver desglose del costo consumido")
    ).to_be_visible()
    expect(dialog).to_have_count(0)

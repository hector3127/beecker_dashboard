"""Business Overview en un navegador real: cifras, periodo, avisos y corte."""

import json
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect

from apps.portal.services.facturability import build_month_facturability
from apps.portal.services.operations_summary import build_operations_summary

pytestmark = pytest.mark.django_db(transaction=True)

PAGE = "/"
SCREEN = "**/api/v1/screens/executive/?*"
SCREEN_BARE = "**/api/v1/screens/executive/"
REFRESH = "**/api/v1/screens/executive/actualizar/**"

FIGURES = {
    "finance": {
        "revenue": {"invoiced": 1897644.14, "collections_percent": 68},
        "costs": {
            "cost": 500000,
            "complete": False,
            "projects": [
                {"id": "A", "cost": 500000, "complete": True},
                {
                    "id": "B",
                    "cost": None,
                    "complete": False,
                    "error": "Sin tarifa",
                },
            ],
            "pending": 1,
        },
    },
    "operations": {
        "partial": False,
        "projects": 10,
        "etc": 36890,
        "capacity_consumed_hours": 36890,
        "capacity_base": 90900,
        "advance": 40.58,
        "fte": 34.16,
        "facturability": 75.2,
        "investment_operational": 111.8,
        "investment_commercial": 24.5,
        "pending_ids": ["P9"],
        "missing_budget_ids": ["P8"],
    },
    "commercial": {
        "won": 1490000,
        "won_count": 4,
        "delivery": 800,
        "open": 900,
        "delivery_note": "Poly revenue",
        "open_note": "Abiertas",
        "open_rule": True,
        "delivery_rule": True,
    },
    "monthly": {
        "complete": True,
        "months": [
            {"month": "2026-01", "revenue": 100, "cost": 40},
            {"month": "2026-02", "revenue": 200, "cost": None},
        ],
    },
    "accounts": [
        {
            "name": "Grande",
            "slug": "grande",
            "revenue": 1000,
            "gross_profit": 100,
            "margin": 10,
            "projects": 4,
            "partial": False,
        },
        {
            "name": "Heineken México",
            "slug": "heineken-mexico",
            "revenue": 500,
            "gross_profit": 200,
            "margin": 40,
            "projects": 3,
            "partial": True,
        },
    ],
}


def reply(route, data, meta=None, status=200):
    route.fulfill(
        status=status,
        content_type="application/json",
        body=json.dumps({"data": data, "meta": meta or {}}),
    )


@pytest.fixture
def served(portal, datos):
    """Un corte completo y conocido."""
    meta = {"loaded_at": "2026-10-22T10:00:00-06:00", "blocks": {}}
    portal.route(SCREEN, lambda r: reply(r, FIGURES, meta))
    portal.route(SCREEN_BARE, lambda r: reply(r, FIGURES, meta))
    portal.route(
        REFRESH,
        lambda r: reply(
            r,
            {
                "state": "ready",
                "partial": False,
                "blocks": {
                    "financial": True,
                    "commercial": True,
                    "operations": True,
                },
            },
        ),
    )


def test_the_prepared_cut_fills_every_card_without_extra_queries(
    portal, served
):
    portal.goto(portal.base + PAGE)

    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    expect(portal.locator("#executive-collections")).to_have_text("68%")
    expect(portal.locator("#executive-margin")).to_have_text("74%*")
    expect(portal.locator("#executive-margin-note")).to_contain_text(
        "Parcial con costos disponibles"
    )
    expect(portal.locator("#executive-ops-etc")).to_have_text("36,8 h")
    expect(portal.locator("#executive-ops-advance")).to_have_text("41%")
    expect(portal.locator("#executive-ops-fte")).to_have_text("90,9 h")
    expect(portal.locator("#executive-ops-investment-commercial")).to_have_text(
        "25 h"
    )
    expect(portal.locator("#executive-ops-cut")).to_have_count(0)
    expect(portal.locator("#commercial-won")).to_have_text("1.49M")
    expect(portal.locator("#commercial-delivery-note")).to_contain_text("Poly")
    expect(portal.locator("#portal-freshness-text")).to_have_text(
        "Datos al 22/10/2026, 10:00"
    )
    assert portal.locator("main").count() == 1
    expect(portal.locator("#monthly-profit-chart svg")).to_be_visible()
    expect(portal.locator("#executive-cut-status")).to_have_text("")


def test_pending_lists_open_in_a_dialog_and_return_focus(portal, served):
    portal.goto(portal.base + PAGE)

    blockers = portal.locator("#executive-cost-blockers")
    expect(blockers).to_have_text("1 proyecto con costos por revisar")
    blockers.click()
    dialog = portal.locator("dialog.portal-pending-dialog")
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text("Sin tarifa")
    portal.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(blockers).to_be_focused()

    portal.locator("#executive-ops-status").click()
    expect(portal.locator("dialog.portal-pending-dialog")).to_contain_text(
        "Sin presupuesto"
    )
    expect(portal.locator("dialog.portal-pending-dialog")).to_contain_text(
        "Consumo pendiente"
    )


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_operations_hierarchy_and_complete_hours_fit_the_card(
    portal, served, enforced_csp, width
):
    figures = json.loads(json.dumps(FIGURES))
    figures["operations"].update(
        capacity_base=93958,
        capacity_consumed_hours=113210,
        advance=120.49,
        facturability=88,
        facturability_partial=True,
        investment_operational=4365,
        investment_commercial=9876,
        capacity_estimated=True,
        capacity_cutoff="2026-11-18",
        facturability_capacity=93958,
        facturability_billable_hours=82683.04,
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.route(
        SCREEN_BARE,
        lambda r: reply(r, figures, {"loaded_at": "2026-11-18T10:00:00-06:00"}),
    )
    portal.set_viewport_size({"width": width, "height": 1100})
    portal.goto(portal.base + PAGE)
    card = portal.locator(".executive-operations-card")
    expect(portal.locator("#executive-ops-facturability")).to_have_text("88%*")
    expect(portal.locator("#executive-ops-facturability")).to_have_attribute(
        "title",
        "82,683.04 h facturables ÷ 93,958 h de capacidad · Capacidad instalada",
    )
    expect(portal.locator(".ops-facturability-main b")).to_have_count(0)
    expect(portal.locator("#executive-ops-facturability-state b")).to_have_text(
        "88%*"
    )
    expect(portal.locator("#executive-ops-fte")).to_have_text("93,9 h")
    expect(portal.locator("#executive-ops-capacity-note")).not_to_contain_text(
        "Horas registradas al"
    )
    expect(portal.locator("#executive-ops-capacity-note")).to_contain_text(
        "Capacidad estimada"
    )
    expect(portal.locator("#executive-ops-etc")).to_have_text("113,2 h")
    expect(portal.locator("#executive-ops-etc")).to_have_attribute(
        "title", "113,210 horas"
    )
    expect(portal.locator(".ops-capacity-scale")).to_have_count(0)
    expect(portal.locator("#executive-ops-excess svg")).to_be_visible()
    expect(portal.locator(".ops-excess-label")).to_have_count(0)
    for kind in ["facturability", "operational", "commercial"]:
        expect(portal.locator(f'[data-ops-icon="{kind}"]')).to_be_visible()
    expect(portal.locator("#executive-ops-excess")).to_have_attribute(
        "title", "Consumo superior al 100% de la capacidad"
    )
    expect(portal.locator("#executive-ops-investment-commercial")).to_have_text(
        "9,876 h"
    )
    expect(
        portal.locator("#executive-ops-facturability-panel")
    ).to_have_attribute("data-state", "medium")
    expect(portal.locator(".ban>div:nth-child(2)>p")).to_have_count(0)
    expect(
        card.get_by_text("Horas registradas ÷ capacidad base")
    ).to_have_count(0)
    assert card.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
    assert portal.locator(".executive-cards").evaluate(
        "e => [...e.querySelectorAll('b')].every(n => "
        "n.scrollWidth <= n.clientWidth + 1)"
    )
    boxes = [
        portal.locator(selector).bounding_box()
        for selector in (
            ".ops-facturability",
            ".ops-capacity-grid",
            ".ops-investments",
        )
    ]
    assert all(boxes)
    assert boxes[0]["y"] < boxes[1]["y"] < boxes[2]["y"]
    folder = Path("tmp/design/executive-operations")
    folder.mkdir(parents=True, exist_ok=True)
    portal.locator(".executive-cards").screenshot(
        path=str(folder / f"cards-{width}.png")
    )
    assert errors == []


@pytest.mark.parametrize(
    ("value", "tone", "label"),
    [
        (70, "low", "70%"),
        (89, "medium", "89%"),
        (89.6, "high", "90%"),
        (90, "high", "90%"),
        (95, "high", "95%"),
        (None, "pending", "Pendiente"),
    ],
)
def test_operations_traffic_light_has_text_and_clears_missing_values(
    portal, served, value, tone, label
):
    figures = json.loads(json.dumps(FIGURES))
    figures["operations"].update(
        facturability=value, investment_commercial=None
    )
    portal.route(
        SCREEN_BARE,
        lambda r: reply(r, figures, {"loaded_at": "2026-11-18T10:00:00-06:00"}),
    )
    portal.goto(portal.base + PAGE)
    expect(
        portal.locator("#executive-ops-facturability-panel")
    ).to_have_attribute("data-state", tone)
    expect(portal.locator("#executive-ops-facturability-state")).to_have_text(
        label
    )
    colors = {
        "low": "rgb(213, 141, 155)",
        "medium": "rgb(200, 161, 93)",
        "high": "rgb(111, 180, 157)",
        "pending": "rgb(163, 155, 181)",
    }
    expect(portal.locator(".ops-icon-facturability")).to_have_css(
        "color", colors[tone]
    )
    expect(portal.locator(".ops-icon-operational")).to_have_css(
        "color", "rgb(112, 178, 150)"
    )
    expect(portal.locator("#executive-ops-investment-commercial")).to_have_text(
        "Pendiente"
    )


def test_cards_have_no_information_buttons_and_keep_the_glossary(
    portal, served
):
    portal.goto(portal.base + PAGE)
    expect(
        portal.locator(".executive-cards .executive-info-button")
    ).to_have_count(0)
    expect(portal.locator(".executive-cards [data-method]")).to_have_count(0)
    expect(
        portal.get_by_role("link", name="Glosario de indicadores")
    ).to_be_visible()
    expect(portal.locator("#executive-method-dialog")).to_be_hidden()


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_ranking_compares_every_account_and_keeps_the_choice_in_the_url(
    portal, served, width
):

    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)

    expect(portal.locator("#healthy-account-count")).to_have_text(
        "1 de 1 cuentas"
    )
    portal.select_option("#ranking-sort", "revenue")
    expect(portal.locator("#healthy-financial-accounts")).to_contain_text(
        "Grande"
    )
    assert "ranking_criterio=revenue" in portal.url
    panel = portal.locator(".ranking-section")
    search_box = portal.locator("#ranking-search").bounding_box()
    sort_box = portal.locator("#ranking-sort").bounding_box()
    button_box = panel.locator(".ranking-all").bounding_box()
    assert sort_box and button_box and search_box
    assert abs(sort_box["y"] - button_box["y"]) <= 1
    assert abs(sort_box["height"] - button_box["height"]) <= 1
    if width > 700:
        assert abs(search_box["y"] - button_box["y"]) <= 1
    expect(panel.locator(".ranking-open")).to_have_count(0)
    account = portal.locator(
        "#healthy-financial-accounts .ranking-account"
    ).first
    assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
    output = Path("tmp/design/account-rankings")
    output.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(output / f"rankings-{width}.png"))
    account.click()
    portal.wait_for_url(re.compile(r"/cuenta/grande/\?nombre=Grande"))


def test_absent_blocks_show_loading_and_a_ready_cut_is_applied_once(
    portal, datos
):
    state = {"calls": 0}
    partial = {**FIGURES, "commercial": None}

    def screen(route):
        ready = state["calls"] > 0
        reply(
            route,
            FIGURES if ready else partial,
            {"loaded_at": "2026-10-22T10:00:00-06:00"},
        )

    def refresh(route):
        state["calls"] += 1
        reply(
            route,
            {
                "state": "ready",
                "partial": False,
                "blocks": {
                    "financial": True,
                    "commercial": True,
                    "operations": True,
                },
            },
        )

    portal.route(SCREEN, screen)
    portal.route(SCREEN_BARE, screen)
    portal.route(REFRESH, refresh)
    portal.goto(portal.base + PAGE)

    expect(portal.locator("#commercial-won")).to_have_text(
        "1.49M", timeout=20000
    )
    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    assert state["calls"] >= 1


def test_a_failed_preparation_removes_the_skeleton_and_keeps_valid_data(
    portal, datos
):
    partial = {**FIGURES, "commercial": None}
    portal.route(
        SCREEN,
        lambda r: reply(r, partial, {"loaded_at": "2026-10-22T10:00:00-06:00"}),
    )
    portal.route(
        SCREEN_BARE,
        lambda r: reply(r, partial, {"loaded_at": "2026-10-22T10:00:00-06:00"}),
    )
    portal.route(REFRESH, lambda r: reply(r, {"state": "failed", "blocks": {}}))
    portal.goto(portal.base + PAGE)

    expect(portal.locator("#commercial-won")).to_have_text("No disponible")
    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    expect(portal.locator("#executive-cut-status")).to_have_text(
        "No se pudo completar. Se conserva el corte mostrado."
    )


def test_prepared_cut_requires_no_manual_refresh_or_extra_requests(
    portal, served
):
    requests = []
    portal.on(
        "request",
        lambda request: requests.append((request.method, request.url)),
    )
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    expect(portal.locator("#executive-prepare")).to_have_count(0)
    assert not [
        request
        for request in requests
        if "/executive/actualizar/" in request[1]
    ]


def test_period_picker_applies_a_range_and_validates_it(portal, served):
    portal.goto(portal.base + PAGE)
    portal.locator("#executive-date-picker summary").click()
    form = portal.locator("#executive-period-form")
    expect(
        form.locator("[data-quick], [data-tab], #picker-year, #picker-quarter")
    ).to_have_count(0)
    expect(portal.locator("#picker-preview")).not_to_be_empty()
    form.locator("#picker-month-left [data-date]:not(.outside)").nth(9).click()
    expect(portal.locator("#executive-date-picker")).to_have_attribute(
        "open", ""
    )
    form.locator("#picker-month-left [data-date]:not(.outside)").nth(19).click()
    expect(portal.locator("#executive-date-picker")).to_have_attribute(
        "open", ""
    )
    expect(form.get_by_role("button", name="Aplicar periodo")).to_be_visible()

    form.locator('input[name="desde"]').fill("2026-03-10")
    form.locator('input[name="hasta"]').fill("2026-03-01")
    form.get_by_role("button", name="Aplicar periodo").click()
    expect(portal.locator("#picker-error")).to_have_text(
        "Selecciona una fecha inicial y una fecha final posterior."
    )

    form.locator('input[name="hasta"]').fill("2026-03-31")
    form.get_by_role("button", name="Aplicar periodo").click()
    portal.wait_for_url(re.compile(r"desde=2026-03-10&hasta=2026-03-31"))
    assert "periodo=rango" in portal.url and "vista=custom" in portal.url


def test_one_glossary_link_and_no_broken_capture_control(portal, served):
    portal.goto(portal.base + PAGE)
    expect(portal.locator(".capture-button")).to_have_count(0)
    expect(
        portal.get_by_role("link", name="Glosario de indicadores")
    ).to_have_attribute("href", "/diccionario-datos/")
    expect(portal.locator(".executive-glossary")).to_have_count(0)


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_agreements_are_part_of_the_page(portal, served, width):

    item = {
        "id": 101,
        "account": "Heineken México",
        "title": "Prueba",
        "meeting_source": "direction",
        "meeting_date": "2026-10-21",
        "kind": "pending",
        "owner": "",
        "due_date": "2026-10-29",
        "status": "progress",
        "notes": "Dar seguimiento a consumos de horas proyecto.",
        "actions": {"edit": True, "change_status": True},
    }
    records = [item]
    writes = []

    def agreements(route):
        method = route.request.method
        if method == "GET":
            reply(route, {"items": records, "can_edit": True})
        else:
            values = json.loads(route.request.post_data)
            writes.append((method, values))
            if method == "PATCH":
                item.update(values)
                reply(route, item)
            else:
                created = {**values, "id": 102, "actions": item["actions"]}
                records.append(created)
                reply(route, created, status=201)

    portal.route("**/api/v1/agreements/**", agreements)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    section = portal.locator("#executive-agreements")
    expect(section.locator(".agreement-kind")).to_have_text("Pendiente")
    expect(section.locator("select[name=account]")).to_contain_text(
        "Heineken México"
    )
    expect(section.locator(".agreement-status-select")).to_have_value(
        "progress"
    )
    assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
    output = Path("tmp/design/agreements")
    output.mkdir(parents=True, exist_ok=True)
    section.screenshot(path=str(output / f"followup-{width}.png"))

    toggle = section.locator(".agreement-group-toggle")
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(section.locator(".agreement-status-select")).to_be_hidden()
    toggle.click()
    expect(section.locator(".agreement-status-select")).to_be_visible()
    section.locator("#agreement-search").fill("no coincide")
    expect(section.locator("#agreement-rows")).to_contain_text("Sin acuerdos")
    section.locator("#agreement-search").fill("")
    section.locator("#agreement-filter").select_option("open")
    expect(section.locator("#agreement-rows")).to_contain_text("Sin acuerdos")
    section.locator("#agreement-filter").select_option("")

    section.get_by_role("button", name="Editar", exact=True).click()
    form = section.locator("#agreement-form")
    expect(form).to_be_visible()
    form.locator('[name="title"]').fill("Prueba editada")
    form.locator("#agreement-save").click()
    expect(form).to_be_hidden()
    expect(section.locator("#agreement-rows")).to_contain_text("Prueba editada")
    section.locator(".agreement-status-select").select_option("open")
    expect(section.locator("#agreement-feedback")).to_contain_text(
        "Estado actualizado"
    )
    section.get_by_role("button", name="Completar Prueba editada").click()
    expect(section.locator(".agreement-status-select")).to_have_value("done")
    assert writes[-1] == ("PATCH", {"status": "done"})

    section.locator("#agreement-new").click()
    form.locator('[name="account"]').select_option("Heineken México")
    form.locator('[name="meeting_date"]').fill("2026-10-24")
    form.locator('[name="title"]').fill("Nuevo pendiente")
    form.locator("#agreement-save").click()
    expect(form).to_be_hidden()
    expect(section.locator("#agreement-rows")).to_contain_text(
        "Nuevo pendiente"
    )
    assert writes[-1][0] == "POST"


def test_followup_read_only_keeps_writes_unavailable(portal, served):
    record = {
        "id": 1,
        "account": "Heineken México",
        "title": "Solo lectura",
        "status": "open",
        "kind": "pending",
        "actions": {"edit": False, "change_status": False},
    }
    portal.route(
        "**/api/v1/agreements/**",
        lambda r: reply(r, {"items": [record], "can_edit": False}),
    )
    portal.goto(portal.base + PAGE)
    section = portal.locator("#executive-agreements")
    expect(section.locator(".agreement-status-select")).to_be_disabled()
    expect(section.locator("#agreement-new")).to_be_hidden()
    expect(
        section.get_by_role("button", name="Editar", exact=True)
    ).to_have_count(0)
    expect(section.locator(".agreement-close")).to_have_count(0)


def test_amounts_sent_as_decimal_text_are_not_shown_as_pending(portal, served):
    # El servidor manda los importes Decimal como texto, no como número.
    figures = json.loads(json.dumps(FIGURES))
    figures["finance"]["revenue"]["invoiced"] = "1897644.14"
    figures["commercial"]["delivery"] = "415926.17"
    meta = {"loaded_at": "2026-10-22T10:00:00-06:00", "blocks": {}}
    portal.route(SCREEN, lambda r: reply(r, figures, meta))
    portal.route(SCREEN_BARE, lambda r: reply(r, figures, meta))

    portal.goto(portal.base + PAGE)

    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    expect(portal.locator("#commercial-delivery")).to_have_text("415K")


@pytest.mark.parametrize("width", [1450, 1120, 900, 390, 320])
def test_soft_card_design_keeps_values_actions_and_mobile_layout(
    portal, served, width
):

    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    cards = portal.locator(".executive-cards")
    expect(cards.locator(".executive-card-art")).to_have_count(3)
    expect(cards.locator(".metric-gauge")).to_have_count(1)
    expect(
        cards.locator(
            '[aria-label="Facturación mensual del periodo seleccionado"]'
        )
    ).to_be_visible()
    # Only one month has costs in this fixture: never invent a margin trend.
    expect(
        cards.locator(
            '[aria-label="Margen mensual con los costos disponibles '
            'del periodo seleccionado"]'
        )
    ).to_have_count(0)
    expect(cards).not_to_contain_text("vs. mismo periodo")
    expect(cards).not_to_contain_text("Meta 60%")
    for card in cards.locator(".executive-card").all():
        bounds = card.bounding_box()
        assert (
            bounds
            and bounds["x"] >= 0
            and bounds["x"] + bounds["width"] <= width + 1
        )
        assert card.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
        expect(card.locator(".executive-detail-link")).to_be_visible()
    expect(cards.locator(".executive-info-button")).to_have_count(0)
    output = Path("tmp/design/executive-cards")
    output.mkdir(parents=True, exist_ok=True)
    cards.screenshot(path=str(output / f"cards-{width}.png"))


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_monthly_reference_design_preserves_financial_measures(
    portal, served, width
):

    figures = json.loads(json.dumps(FIGURES))
    revenues = [
        232000,
        192000,
        190000,
        211000,
        208000,
        195000,
        152000,
        197000,
        183000,
    ]
    costs = [110000, 101000, 100000, 85000, 88000, 88000, 94000, 85000, 90000]
    revenues += [None, None, None]
    costs += [None, None, None]
    figures["monthly"]["complete"] = False
    figures["monthly"]["months"] = [
        {"month": f"2026-{i + 1:02}", "revenue": r, "cost": c, "future": i >= 9}
        for i, (r, c) in enumerate(zip(revenues, costs, strict=True))
    ]
    meta = {"loaded_at": "2026-10-24T10:00:00-06:00", "blocks": {}}
    portal.route(SCREEN, lambda r: reply(r, figures, meta))
    portal.route(SCREEN_BARE, lambda r: reply(r, figures, meta))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE + "?periodo=anio&anio=2026")
    panel = portal.locator(".executive-monthly")
    chart = panel.locator("#monthly-profit-chart svg")
    expect(chart).to_be_visible()
    expect(chart.locator(".monthly-revenue-bar")).to_have_count(9)
    expect(chart.locator(".monthly-cost-bar")).to_have_count(9)
    expect(chart.locator("circle")).to_have_count(9)
    expect(chart.locator(".monthly-margin-label")).to_have_count(9)
    for label in chart.locator(".monthly-margin-label").all():
        expect(label).to_be_visible()
    expect(panel.locator(".monthly-frequency")).to_have_count(0)
    expect(panel.locator(".executive-chart-legend")).to_contain_text("Costos")
    expect(panel.locator("#monthly-profit-state")).to_contain_text("parcial")
    expect(chart).to_contain_text("300K")
    for name in [
        "ene",
        "feb",
        "mar",
        "abr",
        "may",
        "jun",
        "jul",
        "ago",
        "sep",
        "oct",
        "nov",
        "dic",
    ]:
        expect(
            chart.locator("text").filter(has_text=re.compile(f"^{name}$"))
        ).to_have_count(1)
    expect(chart.locator("text").filter(has_text="Futuro")).to_have_count(3)
    panel.locator(".monthly-panel-info summary").click()
    expect(panel.locator("#monthly-profit-note")).to_be_visible()
    expect(panel.locator("#monthly-profit-note")).to_contain_text(
        "DataRevenue G"
    )
    panel.locator(".monthly-panel-info summary").click()
    assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
    if width > 900:
        assert panel.locator("#monthly-profit-chart").evaluate(
            "e => e.scrollWidth <= e.clientWidth + 1"
        )
    output = Path("tmp/design/monthly-profit")
    output.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(output / f"monthly-{width}.png"))


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_indicator_glossary_is_available_without_repeating_the_definitions(
    portal, served, width
):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    expect(
        portal.get_by_role("link", name="Glosario de indicadores")
    ).to_be_visible()
    expect(portal.locator(".indicator-glossary")).to_have_count(0)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= window.innerWidth"
    )


def test_ranking_uses_account_logo_without_date_titles(portal, served):
    from io import BytesIO

    from PIL import Image

    from apps.portal.models import AccountLogo

    picture = BytesIO()
    Image.new("RGB", (50, 50), "green").save(picture, "PNG")
    AccountLogo.objects.create(
        key="heineken mexico",
        account="Heineken México",
        image=picture.getvalue(),
    )
    portal.goto(portal.base + PAGE)
    expect(portal.locator(".ranking-card.healthy h3")).to_have_text(
        "Cuentas sanas"
    )
    expect(portal.locator(".ranking-card.unhealthy h3")).to_have_text(
        "Cuentas no sanas"
    )
    image = portal.locator("#healthy-financial-accounts .ranking-logo img")
    expect(image).to_be_visible()
    assert image.evaluate("node=>node.complete && node.naturalWidth>0")
    portal.select_option("#ranking-sort", "revenue")
    expect(
        portal.locator("#unhealthy-financial-accounts .ranking-logo img")
    ).to_be_visible()
    expect(
        portal.locator("#healthy-financial-accounts .ranking-logo")
    ).to_have_attribute("data-initials", "GRA")
    folder = Path("tmp/design/ranking-logos")
    folder.mkdir(parents=True, exist_ok=True)
    portal.locator(".ranking-section").screenshot(
        path=str(folder / "rankings.png")
    )


def test_failed_preparation_keeps_figures_without_a_manual_refresh_control(
    portal, datos, enforced_csp
):
    partial = {**FIGURES, "commercial": None}
    portal.route(
        SCREEN,
        lambda r: reply(r, partial, {"loaded_at": "2026-10-22T10:00:00-06:00"}),
    )
    portal.route(
        SCREEN_BARE,
        lambda r: reply(r, partial, {"loaded_at": "2026-10-22T10:00:00-06:00"}),
    )
    requests = []

    def refresh(route):
        requests.append(route.request.method)
        reply(route, {"state": "failed", "blocks": {}})

    portal.route(REFRESH, refresh)
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#executive-cut-status")).to_have_text(
        "No se pudo completar. Se conserva el corte mostrado."
    )
    expect(portal.locator("#executive-revenue")).to_have_text("1.89M")
    expect(portal.locator("#executive-prepare")).to_have_count(0)
    assert requests == ["GET"]


def test_finance_detail_reconciles_and_capacity_excess_has_clear_label(
    portal, served, enforced_csp
):
    figures = json.loads(json.dumps(FIGURES))
    figures["finance"]["revenue"].update(collected=1290000, total=2397644.14)
    figures["operations"]["etc"] = -500
    figures["operations"]["capacity_consumed_hours"] = 6500
    figures["operations"]["advance"] = 108.33
    portal.route(
        SCREEN_BARE,
        lambda r: reply(r, figures, {"loaded_at": "2026-10-22T10:00:00-06:00"}),
    )
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#executive-ops-balance-label")).to_have_text(
        "Capacidad consumida"
    )
    expect(portal.locator("#executive-ops-etc")).to_have_text("6,5 h")
    expect(portal.locator("#executive-ops-excess")).to_be_visible()
    expect(
        portal.locator('[data-gauge="executive-ops-advance"]')
    ).to_have_count(0)
    expect(portal.locator("#executive-method-dialog")).to_be_hidden()
    expect(portal.locator("#executive-collected")).to_have_text("1.29M")
    expect(portal.locator("#executive-contracted")).to_have_text("2.39M")
    expect(portal.locator("#executive-gross-profit")).to_have_text("1.39M*")
    expect(portal.locator("#executive-cost-coverage")).to_contain_text(
        "1 completos · 0 parciales · 1 sin costo disponible · "
        "2 proyectos incluidos"
    )
    folder = Path("tmp/design/revision-finanzas")
    folder.mkdir(parents=True, exist_ok=True)
    portal.screenshot(path=str(folder / "resumen.png"))
    ids = portal.locator("[id]").evaluate_all(
        "nodes => nodes.map(node => node.id)"
    )
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("width", [1450, 390])
def test_capture_control_is_absent_at_all_widths(portal, served, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    expect(
        portal.get_by_role("button", name="Descargar captura")
    ).to_have_count(0)


@pytest.mark.parametrize("entry", ["detail", "navigation"])
def test_operations_keeps_the_executive_month(
    portal, served, monkeypatch, entry
):
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 18)
    )
    summary = build_operations_summary(
        [
            replace(build_month_facturability(month, {}), global_percent=value)
            for month, value in [("2026-09", 110.62), ("2026-11", 46.68)]
        ],
        month_closed=False,
    )
    monkeypatch.setattr(
        "apps.portal.views.operations_summary_data",
        lambda refresh=False: summary,
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.goto(portal.base + "/?periodo=mes&anio=2026&mes=9")
    link = (
        portal.locator(".ops-detail-link")
        if entry == "detail"
        else portal.get_by_role("navigation").get_by_role(
            "link", name="Operativa"
        )
    )
    expect(link).to_have_attribute(
        "href",
        "/operativa/?mes_facturabilidad=2026-09&mes_capacidad=2026-09",
    )
    link.click()
    chart = portal.locator("#facturability-summary")
    expect(chart.locator(".billing-value")).to_have_text("110.62%")
    expect(chart.locator(".billing-label")).to_contain_text("Septiembre 2026")
    expect(chart.locator('.billing-bar[aria-pressed="true"]')).to_have_attribute(
        "aria-label", "Septiembre 2026: 110.6%"
    )
    expect(portal.locator("#ops-capacity-select")).to_have_value("2026-09")
    chart.get_by_role("button", name="Noviembre 2026: 46.7%").click()
    expect(chart.locator(".billing-value")).to_have_text("46.68%")
    assert "mes_facturabilidad=2026-11" in portal.url
    portal.reload()
    expect(chart.locator(".billing-value")).to_have_text("46.68%")
    expect(chart.locator(".billing-label")).to_contain_text(
        "mes en curso · parcial"
    )
    assert errors == []

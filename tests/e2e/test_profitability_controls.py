"""Executive comparisons, on-demand evidence and restrained status colors."""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_profitability_front import install_sources

pytestmark = pytest.mark.django_db(transaction=True)
SHOTS = Path("tmp/profitability-controls-20261208")


def install_control(portal, partial=False, cost_partial=False):
    data = {
        "available": True,
        "through": "2026-12-08",
        "totals": {
            "budget": 100,
            "hours": 120,
            "cost": 1200,
            "hours_complete": not partial,
            "cost_complete": not partial and not cost_partial,
            "budget_projects": 1,
            "projects": 1,
            "percent": None if partial else 120,
            "remaining": None if partial else -20,
            "overrun": None if partial else 20,
        },
        "rows": [
            {
                "id": "AMK.004_CR",
                "account": "Aramark",
                "sources": {
                    "operational": True,
                    "commercial": False,
                    "azure": True,
                    "clockify": True,
                },
                "issues": [{"code": "commercial_link"}],
            }
        ],
        "issues": [
            {
                "id": "AMK.004_CR",
                "account": "Aramark",
                "code": "hours_overrun",
                "message": "El consumo supera el presupuesto vigente.",
                "source": "Clockify / Presupuesto",
                "owner": "DM",
                "rows": [142],
            }
        ],
    }
    portal.route(
        "**/api/v1/profitability/control/**",
        lambda route: route.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_comparison_review_and_help_on_all_levels(portal, settings, width):
    settings.CSP_ENFORCE = True
    install_sources(portal)
    install_control(portal)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    SHOTS.mkdir(parents=True, exist_ok=True)
    urls = [
        "/operativa/cuentas/",
        "/operativa/cuentas/estado/?nombre=Aramark",
        "/operativa/cuentas/proyecto/?nombre=Aramark&id=AMK.004_CR",
    ]
    for level, url in enumerate(urls):
        portal.goto(portal.base + url)
        control = portal.locator(".profit-control")
        expect(control).to_be_visible()
        expect(control.locator(".profit-ring strong")).to_have_text("120%")
        expect(control).to_contain_text("Horas excedidas")
        expect(control).to_contain_text("20 h")
        expect(control).to_have_class("profit-panel profit-control has-overrun")
        expect(
            portal.locator("#profit-tabs [aria-current='page']")
        ).to_have_count(1)
        expect(
            portal.locator(
                "#profit-content > .profit-panel > .profit-footnote:visible"
            )
        ).to_have_count(0)
        expect(portal.locator(".profit-app-name:visible")).to_have_count(0)
        for button in portal.locator(
            ".profit-metric .profit-help>button"
        ).all():
            button.focus()
            metric_tip = button.locator("..").get_by_role("tooltip")
            expect(metric_tip).to_be_visible()
            bounds = metric_tip.bounding_box()
            assert (
                bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= width + 1
            )
            portal.keyboard.press("Escape")
            expect(metric_tip).not_to_be_visible()
        # No inline styles, including the progress ring: CSP remains enforced.
        expect(portal.locator("#profit-content [style]")).to_have_count(0)
        info = control.get_by_role(
            "button", name="Información de Presupuesto y consumo"
        )
        info.focus()
        tip = control.get_by_role("tooltip")
        expect(tip).to_be_visible()
        expect(tip).to_contain_text("KO original sigue por confirmar")
        portal.keyboard.press("Escape")
        expect(tip).not_to_be_visible()
        info.hover()
        expect(tip).to_be_visible()
        assert portal.evaluate(
            "document.documentElement.scrollWidth <= innerWidth + 1"
        )
        portal.get_by_role(
            "heading", name="Presupuesto y consumo", exact=True
        ).hover()
        control.get_by_text("Cruce de fuentes", exact=True).click()
        expect(
            control.get_by_role("link", name="AMK.004_CR", exact=True)
        ).to_be_visible()
        expect(
            control.get_by_role("link", name="AMK.004_CR", exact=True)
        ).to_have_attribute("href", re.compile("id=AMK.004_CR"))
        control.get_by_role("button", name="1 pendiente por revisar").click()
        review = portal.get_by_role("dialog")
        expect(
            review.get_by_role("heading", name="Pendientes de revisión")
        ).to_be_visible()
        search = review.get_by_role("searchbox", name="Buscar pendiente")
        search.fill("no existe")
        expect(
            review.get_by_text("Sin pendientes para esta búsqueda.")
        ).to_be_visible()
        search.fill("DM")
        expect(
            review.get_by_text("El consumo supera el presupuesto vigente.")
        ).to_be_visible()
        expect(review.locator(".profit-badge-bad")).to_be_visible()
        sources = review.locator(".profit-source-column")
        expect(sources).to_be_visible()
        pending_bounds = review.locator(".profit-review").bounding_box()
        source_bounds = sources.bounding_box()
        if width > 700:
            assert source_bounds["x"] > pending_bounds["x"]
            assert abs(source_bounds["y"] - pending_bounds["y"]) < 2
        else:
            assert source_bounds["y"] > pending_bounds["y"]
        source = sources.locator(".profit-source").filter(has_text="SOW / ODC")
        source.locator("summary").click()
        expect(source.locator("p")).to_be_visible()
        assert review.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
        if level == 0:
            output = Path("outputs/source-dialog-columns-20261209")
            output.mkdir(parents=True, exist_ok=True)
            review.screenshot(path=str(output / f"dialog-{width}.png"))
        portal.keyboard.press("Escape")
        expect(review).not_to_be_visible()
        assert portal.evaluate(
            "document.documentElement.scrollWidth <= innerWidth + 1"
        )
        portal.screenshot(
            path=str(SHOTS / f"level-{level}-{width}.png"), full_page=True
        )
    assert not errors


def test_partial_comparison_and_individual_entry_trace(portal):
    install_sources(portal)
    install_control(portal, partial=True)
    detail = {
        "available": True,
        "complete": True,
        "hours": 1.5,
        "cost": 15,
        "people": [
            {
                "name": "Ana",
                "band": "B1",
                "hours": 1.5,
                "rate": 10,
                "cost": 15,
                "month": "2026-11",
                "rate_year": 2026,
                "rate_revision": 1,
                "source_sheet": "Vigente",
                "source_row": 2,
                "entry_ids": ["clock-123"],
            }
        ],
        "entries": [
            {
                "entry_id": "clock-123",
                "person": "Ana",
                "band": "B1",
                "date": "2026-11-12",
                "hours": 1.5,
                "cost": 15,
                "task": "Discovery_S1",
                "rate_source_row": 9,
            }
        ],
    }
    portal.route(
        "**/api/v1/profitability/project-workforce/**",
        lambda route: route.fulfill(
            content_type="application/json",
            body=json.dumps({"data": detail, "meta": {}}),
        ),
    )
    portal.goto(
        portal.base
        + "/operativa/cuentas/proyecto/?nombre=Aramark&id=AMK.004_CR"
    )
    control = portal.locator(".profit-control")
    expect(control.locator(".profit-ring strong")).to_have_text("—")
    expect(control).not_to_have_class("profit-panel profit-control has-overrun")
    expect(control).to_contain_text("Datos parciales")
    expect(control).not_to_contain_text("Horas excedidas")
    portal.get_by_role("button", name="Ver registros de Ana").click()
    trace = portal.locator(".profit-trace-row")
    expect(trace).to_be_visible()
    expect(trace).to_contain_text("clock-123")
    expect(trace).to_contain_text("Discovery_S1")
    expect(trace).to_contain_text("1 h 30 min")
    expect(trace).to_contain_text("Master rates · fila 9")
    portal.get_by_role("button", name="Ver registros de Ana").click()
    expect(trace).not_to_be_visible()


def test_hours_can_be_complete_while_cost_is_partial(portal):
    install_sources(portal)
    install_control(portal, cost_partial=True)
    portal.goto(portal.base + "/operativa/cuentas/")
    control = portal.locator(".profit-control")
    expect(control.locator(".profit-ring strong")).to_have_text("120%")
    expect(control).to_contain_text("Datos parciales")
    expect(
        control.locator(".profit-control-stat").last.locator("strong")
    ).to_have_text("$1 k*")


def test_account_with_own_source_and_no_financial_row_is_consultable(portal):
    install_sources(portal)
    install_control(portal)
    portal.route(
        "**/api/v1/profitability/portfolio/**",
        lambda route: route.fulfill(
            content_type="application/json",
            body=json.dumps(
                {"data": {"accounts": [], "totals": {}}, "meta": {}}
            ),
        ),
    )
    portal.goto(portal.base + "/operativa/cuentas/estado/?nombre=Aramark")
    expect(
        portal.get_by_role("heading", name="Aramark", exact=True)
    ).to_be_visible()
    expect(portal.locator(".profit-control")).to_contain_text("100 h")
    expect(
        portal.get_by_role("heading", name="Estado de resultados", exact=True)
    ).to_be_visible()
    expect(
        portal.get_by_role("heading", name="No se pudo completar la consulta")
    ).to_have_count(0)

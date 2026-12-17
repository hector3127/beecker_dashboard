"""Financial navigation, pending sources, filters and responsive layout."""

import json
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.django_db(transaction=True)


def install_sources(portal):
    seen = []
    account = {
        "name": "Aramark",
        "revenue": 1000000,
        "cost": 500000,
        "gross_profit": 500000,
        "margin": 50,
        "pending": 1,
        "projects": 1,
        "investment_cost": 200,
        "url": "/cuenta/aramark/?nombre=Aramark",
    }
    project = {
        "id": "AMK.004_CR",
        "name": "Data Retrieve",
        "revenue": 1000000,
        "cost": 1314,
        "hours": 114,
        "complete": False,
        "gross_profit": 998686,
        "margin": 99.86,
        "sold_margin": 60,
        "sold_partial": False,
    }

    def route(request):
        path = urlparse(request.request.url).path
        query = parse_qs(urlparse(request.request.url).query)
        seen.append((path, query))
        if path.endswith("profitability/portfolio/"):
            data = {
                "accounts": [
                    account,
                    {
                        "name": "Sin datos",
                        "revenue": None,
                        "cost": None,
                        "gross_profit": None,
                        "margin": None,
                    },
                ],
                "totals": {
                    "revenue": {"total": 1000000},
                    "costs": {
                        "cost": 500000,
                        "complete": False,
                        "projects": [{"cost": 500000}],
                    },
                },
                "project_dates": {
                    "amk.004_cr": {"start": "2026-05-01", "end": "2026-11-27"}
                },
                "clockify_from": "2024-08-01",
                "revenue_from": "2026-01-01",
            }
        elif path.endswith("screens/margenes/"):
            data = {
                "accounts": [
                    {
                        "account": "Aramark",
                        "sold_margin": 60,
                        "sold_partial": False,
                    }
                ]
            }
        elif path.endswith("costs/summary/"):
            data = {"projects": [project], "preparing": False}
        elif path.endswith("screens/cuenta/"):
            data = {
                "available": True,
                "projects": [
                    {
                        "id": "AMK.004_CR",
                        "name": "Data Retrieve",
                        "service": "IxB",
                        "budget": 61,
                    }
                ],
            }
        elif path.endswith("profitability/project-workforce/"):
            data = {
                "available": True,
                "complete": True,
                "hours": 114,
                "cost": 1596,
                "missing_hours": 0,
                "people": [
                    {
                        "name": "Persona de prueba",
                        "band": "B1",
                        "hours": 114,
                        "rate": 14,
                        "cost": 1596,
                        "month": "2026-11",
                        "rate_year": 2026,
                        "rate_revision": 1,
                        "source_sheet": "Vigente",
                        "source_row": 2,
                    }
                ],
            }
        else:
            request.fallback()
            return
        request.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        )

    portal.route("**/api/v1/**", route)
    return seen


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_portfolio_account_project_flow_and_sources(portal, width, settings):
    settings.CSP_ENFORCE = True
    seen = install_sources(portal)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/cuentas/?periodo=anio&anio=2026")
    expect(
        portal.get_by_role("heading", name="Portafolio de cuentas")
    ).to_be_visible()
    main_nav = portal.get_by_role("navigation", name="Navegación principal")
    expect(main_nav.get_by_role("link")).to_have_count(3)
    expect(
        main_nav.get_by_role("link", name="Operativa", exact=True)
    ).to_have_attribute("aria-current", "page")
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    expect(portal.get_by_role("link", name="Ver cuenta").first).to_be_visible()
    search = portal.get_by_role("searchbox", name="Buscar cuenta")
    search.fill("no existe")
    expect(
        portal.get_by_text("No hay cuentas para estos filtros.")
    ).to_be_visible()
    search.fill("Aramark")
    portal.get_by_role("radio", name="Mensual", exact=True).check(force=True)
    portal.locator("#profit-month").select_option("11")
    portal.get_by_role("button", name="Aplicar periodo").click()
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    assert any(
        q.get("periodo") == ["mes"] and q.get("mes") == ["11"] for _, q in seen
    )
    shots = Path("outputs/profitability-front-20261202")
    shots.mkdir(parents=True, exist_ok=True)
    portal.screenshot(
        path=str(shots / f"portfolio-{width}.png"), full_page=True
    )
    portal.get_by_role("link", name="Ver cuenta").first.click()
    expect(
        portal.get_by_role("heading", name="Aramark", exact=True)
    ).to_be_visible()
    expect(
        portal.get_by_role("heading", name="Estado de resultados", exact=True)
    ).to_be_visible()
    expect(
        portal.get_by_role("radio", name="Mensual", exact=True)
    ).to_be_checked()
    expect(portal.get_by_role("link", name="Ver proyecto")).to_be_visible()
    portal.screenshot(path=str(shots / f"account-{width}.png"), full_page=True)
    portal.get_by_role("link", name="Ver proyecto").click()
    expect(
        portal.get_by_role("heading", name="AMK.004_CR · Data Retrieve")
    ).to_be_visible()
    expect(portal.get_by_text("Persona de prueba", exact=True)).to_be_visible()
    # The estimate uses the new HR source from 2026, separately from finance.
    expect(
        portal.get_by_text("GM financiero acumulado", exact=True)
    ).to_be_visible()
    financial_card = portal.locator(".profit-metric").filter(
        has_text="GM financiero acumulado"
    )
    expect(financial_card).not_to_have_class("profit-metric profit-tone-good")
    expect(financial_card.locator("strong")).to_contain_text("*")
    expect(
        portal.get_by_text("Costo operativo estimado", exact=True)
    ).to_be_visible()
    assert any(
        p.endswith("profitability/project-workforce/")
        and q.get("desde") == ["2026-01-01"]
        for p, q in seen
    )
    # Margin compares costs and revenue over the same months only.
    assert any(
        p.endswith("costs/summary/") and q.get("desde") == ["2026-01-01"]
        for p, q in seen
    )
    expect(portal.locator(".profit-statement-total").last).to_contain_text(
        "Pendiente"
    )
    portal.get_by_role(
        "button", name="Fuentes y pendientes", exact=True
    ).click()
    expect(portal.get_by_role("dialog")).to_be_visible()
    expect(
        portal.get_by_role("dialog").get_by_role(
            "heading", name="SOW / ODC", exact=True
        )
    ).to_be_visible()
    portal.keyboard.press("Escape")
    expect(portal.get_by_role("dialog")).not_to_be_visible()
    portal.get_by_role("radio", name="Ciclo de vida").check(force=True)
    portal.get_by_role("button", name="Aplicar periodo").click()
    # Lifecycle no longer needs MPB dates: hours and revenue coverage define it.
    end = f"{date.today().year}-12-31"
    expect(portal.locator("#profit-period-note")).to_have_text(
        f"Ciclo 2026-01-01 a {end}."
    )
    expect(portal.locator("#profit-period-note")).not_to_be_visible()
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    assert any(
        q.get("desde") == ["2026-01-01"] and q.get("hasta") == [end]
        for _, q in seen
    )
    portal.screenshot(path=str(shots / f"project-{width}.png"), full_page=True)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    assert not errors


def test_missing_sources_and_portfolio_lifecycle_are_explicit(portal):
    install_sources(portal)
    portal.goto(portal.base + "/operativa/cuentas/")
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    portal.get_by_role("radio", name="Ciclo de vida").check(force=True)
    portal.get_by_role("button", name="Aplicar periodo").click()
    expect(portal.locator("#profit-period-note")).to_contain_text(
        "Ciclo 2026-01-01 a"
    )
    portal.get_by_role("searchbox", name="Buscar cuenta").fill("Sin datos")
    row = portal.locator("tbody tr:visible")
    expect(row).to_contain_text("Pendiente")
    expect(row).not_to_contain_text("$0")


def test_missing_hr_rate_never_uses_financial_cost_as_a_substitute(portal):
    install_sources(portal)
    data = {
        "available": True,
        "complete": False,
        "cost": None,
        "hours": 114,
        "missing_hours": 114,
        "people": [
            {
                "name": "Persona sin tarifa",
                "hours": 114,
                "missing": True,
                "reason": "Falta tarifa anual",
            }
        ],
    }
    portal.route(
        "**/api/v1/profitability/project-workforce/**",
        lambda request: request.fulfill(
            content_type="application/json", body=json.dumps({"data": data})
        ),
    )
    portal.goto(
        portal.base + "/operativa/cuentas/proyecto/"
        "?nombre=Aramark&id=AMK.004_CR&periodo=anio&anio=2026"
    )
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    card = portal.locator(".profit-metric").filter(
        has_text="Costo operativo estimado"
    )
    expect(card.get_by_text("Pendiente", exact=True)).to_be_visible()
    expect(portal.get_by_text("Falta tarifa anual", exact=True)).to_be_visible()


def test_columns_and_keyboard_dialog(portal):
    install_sources(portal)
    portal.goto(portal.base + "/operativa/cuentas/")
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    portal.get_by_text("Columnas", exact=True).click()
    portal.get_by_role("checkbox", name="Inv. comercial", exact=True).uncheck()
    expect(
        portal.get_by_role("columnheader", name="Inv. comercial", exact=True)
    ).not_to_be_visible()
    portal.keyboard.press("Escape")
    portal.get_by_role(
        "button", name="Fuentes y pendientes", exact=True
    ).click()
    portal.keyboard.press("Escape")
    expect(
        portal.get_by_role("button", name="Fuentes y pendientes", exact=True)
    ).to_be_focused()


@pytest.mark.parametrize("width", [1450, 390])
def test_account_project_list_uses_2026_evidence_and_keeps_unknowns_separate(
    portal, width
):
    install_sources(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    data = {
        "accounts": [
            {
                "name": "Aramark",
                "revenue": 1000000,
                "cost": 500000,
                "projects": 3,
            }
        ],
        "project_catalog": {
            "available": True,
            "accounts": [
                {
                    "name": "Aramark",
                    "active": True,
                    "projects": [
                        {
                            "id": "AMK.004_CR",
                            "state": "eligible",
                            "name": "Data Retrieve",
                            "evidence": ["Clockify"],
                        },
                        {
                            "id": "AMK.2027",
                            "state": "eligible",
                            "name": "Nuevo proyecto",
                            "evidence": ["MPB"],
                        },
                    ],
                    "pending_projects": [
                        {
                            "id": "AMK.UNKNOWN",
                            "state": "pending",
                            "name": "Sin fechas",
                            "evidence": [],
                        }
                    ],
                }
            ],
        },
    }
    portal.route(
        "**/api/v1/profitability/portfolio/**",
        lambda route: route.fulfill(
            content_type="application/json", body=json.dumps({"data": data})
        ),
    )
    portal.goto(
        portal.base
        + "/operativa/cuentas/estado/?nombre=Aramark&periodo=anio&anio=2026"
    )
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    panel = portal.locator(".profit-panel").filter(
        has=portal.get_by_role(
            "heading", name="Proyectos y servicios", exact=True
        )
    )
    expect(
        panel.get_by_role("link", name="AMK.004_CR Data Retrieve")
    ).to_be_visible()
    expect(panel.get_by_text("AMK.2027", exact=True)).to_be_visible()
    expect(panel.get_by_text("AMK.UNKNOWN", exact=True)).to_have_count(0)
    expect(panel.locator("tbody tr").nth(1)).to_contain_text("Pendiente")
    panel.get_by_role("searchbox", name="Buscar proyecto de la cuenta").fill(
        "nuevo"
    )
    expect(panel.locator("tbody tr")).to_have_count(1)
    panel.get_by_role("searchbox", name="Buscar proyecto de la cuenta").fill("")
    panel.get_by_role(
        "combobox", name="Actividad de los proyectos"
    ).select_option("pending")
    expect(panel.get_by_text("AMK.UNKNOWN", exact=True)).to_be_visible()
    expect(panel.get_by_text("AMK.004_CR", exact=True)).to_have_count(0)
    panel.get_by_role(
        "combobox", name="Actividad de los proyectos"
    ).select_option("eligible")
    shots = Path("outputs/profitability-scope-20261216")
    shots.mkdir(parents=True, exist_ok=True)
    portal.screenshot(path=str(shots / f"projects-{width}.png"), full_page=True)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    portal.route(
        "**/api/v1/profitability/project-workforce/**",
        lambda route: route.fulfill(
            content_type="application/json",
            body=json.dumps({"data": {"available": False}}),
        ),
    )
    panel.get_by_role("link", name="AMK.2027 Nuevo proyecto").click()
    expect(portal.locator("#profit-content")).to_have_attribute(
        "aria-busy", "false"
    )
    expect(
        portal.get_by_role("heading", name="AMK.2027 · Nuevo proyecto")
    ).to_be_visible()
    expect(
        portal.get_by_text("No se pudo completar la consulta", exact=True)
    ).to_have_count(0)


def test_group_expands_countries_without_opening_a_group_page(portal):
    install_sources(portal)

    def groups(route):
        route.fulfill(
            content_type="application/json",
            body=json.dumps(
                {
                    "data": {
                        "accounts": [
                            {
                                "name": "Nestlé",
                                "is_group": True,
                                "revenue": 100,
                                "cost": 50,
                                "rows": [
                                    {
                                        "name": "Nestle Mexico",
                                        "revenue": 100,
                                        "cost": 50,
                                    }
                                ],
                            }
                        ],
                        "totals": {},
                    },
                    "meta": {},
                }
            ),
        )

    portal.route("**/api/v1/profitability/portfolio/**", groups)
    portal.goto(portal.base + "/operativa/cuentas/")
    expect(portal.get_by_role("button", name="Ver países")).to_be_visible()
    expect(portal.get_by_role("link", name="Nestle Mexico")).not_to_be_visible()
    portal.get_by_role("button", name="Ver países").click()
    expect(portal.get_by_role("link", name="Nestle Mexico")).to_be_visible()
    portal.get_by_role("searchbox", name="Buscar cuenta").fill("otra")
    expect(portal.get_by_role("link", name="Nestle Mexico")).not_to_be_visible()

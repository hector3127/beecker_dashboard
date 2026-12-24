"""Account financial timeline remains readable with pending sources."""

from datetime import date

import pytest
from playwright.sync_api import expect

from tests.e2e.test_cuenta import PAGE, reply
from tests.e2e.test_cuenta import served as served

pytestmark = pytest.mark.django_db(transaction=True)


def test_annual_cards_and_chart_share_monthly_source_despite_legacy_response(
    portal, served
):
    from tests.e2e.test_cuenta import FINANCE

    months = [
        {
            "month": f"2026-{i:02}",
            "revenue": 100 if i == 1 else 0,
            "cost": 40 if i == 1 else 0,
            "margin": 60 if i == 1 else None,
            "partial": False,
            "pending": [],
        }
        for i in range(1, 13)
    ]
    portal.route(
        "**/api/v1/screens/cuenta/historia-financiera/**",
        lambda route: reply(
            route,
            {
                "months": months,
                "projects": [],
                "pending": [],
                "cutoff": "2026-12-21",
                "sources": ["DataRevenue", "Clockify"],
            },
        ),
    )
    portal.route(
        FINANCE,
        lambda route: reply(
            route,
            {
                "account": {
                    "revenue": 50000,
                    "cost": 80000,
                    "margin": -60,
                    "collections_percent": 80,
                    "collected": 80,
                    "invoiced": 100,
                    "investment_cost": 500,
                    "margin_without_investment": -59,
                }
            },
        ),
    )
    portal.goto(
        portal.base + PAGE + "&periodo=rango&desde=2026-01-01&hasta=2026-12-31"
    )
    expect(portal.locator("#account-finance-revenue")).to_have_text("$100")
    expect(portal.locator("#account-finance-cost")).to_have_text("$40")
    expect(portal.locator("#account-finance-margin")).to_have_text("60%")
    expect(portal.locator("#account-finance-collections")).to_have_text("80%")
    expect(portal.locator("#account-finance-scope")).to_have_text(
        "USD · 2026 · Sin costo del DM"
    )
    expect(
        portal.get_by_role(
            "checkbox", name="Incluir inversión .000", exact=True
        )
    ).to_be_checked()
    portal.get_by_text("Desglose mensual", exact=True).click()
    expect(
        portal.get_by_role(
            "table", name="Estado de resultados mensual de la cuenta · 2026"
        )
        .get_by_text("$40", exact=True)
        .first
    ).to_be_visible()


def test_investment_evidence_filters_and_original_entry_ids(portal, served):
    evidence = {
        "project": "GNP.000",
        "person": "Ana",
        "month": "2026-01",
        "bucket": "commercial",
        "band": "A1",
        "rate": 10,
        "hours": 2,
        "amount": 19.99,
        "partial": False,
        "tags": ["INV_COMERCIAL"],
        "rate_source": "Master rates",
        "band_month": "2026-01",
        "entry_ids": ["clockify-original-1"],
    }
    portal.route(
        "**/api/v1/screens/cuenta/historia-financiera/**",
        lambda route: reply(
            route,
            {
                "months": [],
                "projects": [],
                "sources": ["Clockify"],
                "pending": [],
                "cutoff": "2026-12-18",
                "investment_trace": [evidence],
            },
        ),
    )
    portal.goto(portal.base + PAGE)
    section = portal.get_by_role(
        "region", name="Rentabilidad mensual de la cuenta 2026", exact=True
    )
    section.get_by_text("Detalle de inversiones", exact=True).click()
    table = section.get_by_role("table", name="Origen de las inversiones")
    expect(table.get_by_text("$19.99", exact=True)).to_be_visible()
    table.get_by_text("Ver origen", exact=True).click()
    expect(
        table.get_by_text("IDs de registros: clockify-original-1")
    ).to_be_visible()
    section.get_by_label("Tipo de inversión", exact=True).select_option(
        "product"
    )
    expect(
        section.get_by_text("Sin coincidencias para estos filtros.")
    ).to_be_visible()
    section.get_by_label("Tipo de inversión", exact=True).select_option(
        "commercial"
    )
    section.get_by_label("Buscar inversión", exact=True).fill("Ana")
    expect(table.get_by_text("$19.99", exact=True)).to_be_visible()


@pytest.mark.parametrize("width", [1450, 768, 390])
def test_monthly_history_table_pending_and_no_horizontal_page_overflow(
    portal, served, width
):
    rows = [
        {
            "month": f"2026-{month:02}",
            "revenue": 100 if month == 1 else None,
            "cost": 40 if month == 1 else None,
            "operational": 30 if month == 1 else None,
            "commercial": 10 if month == 1 else None,
            "product": None,
            "investment": None,
            "unclassified": None,
            "gross_profit": 60 if month == 1 else None,
            "margin": 60 if month == 1 else None,
            "partial": True,
            "pending": ["P.001: Tarifa pendiente de Ana."],
        }
        for month in range(1, 13)
    ]
    portal.route(
        "**/api/v1/screens/cuenta/historia-financiera/**",
        lambda route: reply(
            route,
            {
                "months": rows,
                "projects": [{"id": "P.001", "months": rows}],
                "sources": ["DataRevenue", "Clockify"],
                "pending": [],
                "cutoff": "2026-12-18",
            },
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.goto(portal.base + PAGE)
    section = portal.get_by_role(
        "region", name="Rentabilidad mensual de la cuenta 2026", exact=True
    )
    expect(section.get_by_role("img")).to_have_count(3)
    for chart in section.get_by_role("img").all():
        expect(chart).to_be_visible()
    expect(section.get_by_text("USD · Sin costo del DM")).to_be_visible()
    section.get_by_text("Desglose mensual", exact=True).click()
    table = section.get_by_role(
        "table",
        name="Estado de resultados mensual de la cuenta · 2026",
        exact=True,
    )
    expect(table).to_be_visible()
    expect(table.get_by_text("$100*", exact=True)).to_be_visible()
    expect(table.get_by_text("60%*", exact=True)).to_be_visible()
    expect(table.get_by_text("Pendiente", exact=True).first).to_be_attached()
    section.get_by_text("Datos pendientes · 12 meses", exact=True).click()
    section.locator(".account-history-pending summary").nth(1).click()
    expect(
        section.get_by_text("P.001: Tarifa pendiente de Ana.").first
    ).to_be_visible()
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth + 1"
    )
    assert not errors


def test_account_history_uses_the_real_endpoint_envelope(
    portal, served, monkeypatch
):
    portal.unroute("**/api/v1/screens/cuenta/historia-financiera/**")
    from apps.portal.api import account_financial_history as api
    from apps.portal.services.account_financial_history import build_history
    from tests.fakes import InMemorySheetRepository
    from tests.portal.test_account_financial_history import revenue, saved

    reader = InMemorySheetRepository(
        {"DataRevenue": [[], revenue(owner="Clinica Sur")]}
    )
    monkeypatch.setattr(
        api,
        "load_account_financial_history",
        lambda client: build_history(
            client,
            reader,
            {"p.001": {"id": "P.001", "accounts": {"Clinica Sur"}}},
            {"p.001": saved({"a": (40, [])})},
            {"2026-01"},
            date(2026, 12, 18),
        ),
    )
    portal.goto(portal.base + PAGE)
    section = portal.get_by_role(
        "region", name="Rentabilidad mensual de la cuenta 2026", exact=True
    )
    expect(section.get_by_role("img")).to_have_count(3)
    for chart in section.get_by_role("img").all():
        expect(chart).to_be_visible()
    section.get_by_text("Desglose mensual", exact=True).click()
    table = section.get_by_role(
        "table",
        name="Estado de resultados mensual de la cuenta · 2026",
        exact=True,
    )
    expect(table.get_by_text("$100*", exact=True)).to_be_visible()
    expect(table.get_by_text("60%*", exact=True)).to_be_visible()
    expect(section.get_by_role("alert")).to_have_count(0)

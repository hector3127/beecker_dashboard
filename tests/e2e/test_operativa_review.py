"""Revisión ejecutiva: navegación clara y cifras sin gráficos decorativos."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import watch
from tests.e2e.test_eva123 import evas  # noqa: F401
from tests.e2e.test_eva_native import native_site, observed  # noqa: F401
from tests.e2e.test_facturabilidad import facturability  # noqa: F401
from tests.e2e.test_operativa import month, ready

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def review_billing(monkeypatch):
    from apps.portal import views
    from apps.portal.services.operations_summary import build_operations_summary

    summary = build_operations_summary(
        [month("2026-09", "Septiembre 2026", 68.5, 11, 57.5)], month_closed=True
    )
    monkeypatch.setattr(
        views,
        "operations_summary_data",
        lambda refresh=False, **kwargs: summary,
    )


@pytest.fixture
def review_capacity(monkeypatch, datos):
    from apps.portal.services import operational_sources

    original = operational_sources.legacy_capacity
    labels = [
        "Proyectos",
        "Administrativas",
        "Improvement",
        "Vacaciones",
        "Internos",
        "Sin Asignación",
    ]
    monkeypatch.setattr(
        operational_sources,
        "legacy_capacity",
        lambda month: {
            **original(month),
            "categories": [
                {"label": name, "hours": i, "projects": []}
                for i, name in enumerate(labels)
            ],
        },
    )


@pytest.mark.parametrize("width", [1450, 390])
@pytest.mark.usefixtures("datos", "review_billing", "review_capacity")
def test_review_operativa_navigation_and_accessible_breakdown(portal, width):
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/")
    try:
        ready(portal)
    except AssertionError:
        print("Problemas del navegador:", problems)
        print("Estado:", portal.locator("#ops-refresh-status").inner_text())
        print("Alertas:", portal.locator("#ops-alerts").inner_text())
        raise
    expect(portal.locator("#ops-eva-cards")).to_contain_text(
        "Work items abiertos"
    )
    expect(portal.locator("#ops-eva-cards")).not_to_contain_text(
        "Proyectos (TP)"
    )
    expect(portal.locator("#ops-evas .ops-section-action")).to_have_count(0)
    expect(
        portal.locator("#ops-capacity-details .capacity-detail-row")
    ).to_have_count(6)
    expect(portal.locator("#ops-capacity-details")).to_contain_text(
        "Improvement"
    )
    link = portal.get_by_role(
        "link", name="Ver registros de Improvement", exact=True
    )
    expect(link).to_have_attribute(
        "href",
        re.compile(
            r"^/capacidad-instalada/\?mes=\d{4}-\d{2}&categoria=Improvement&vista=matriz$"
        ),
    )
    expect(
        portal.locator("#ops-capacity-details .capacity-detail-row")
    ).to_have_count(6)
    expect(portal.locator(".capacity-detail-panel h3")).to_be_visible()
    expect(portal.locator(".ops-billing-section .ops-links a")).to_have_count(1)
    expect(
        portal.locator("#facturability-summary .billing-value")
    ).to_have_text("68.5%")
    expect(portal.locator(".eva-insights")).to_have_count(0)
    deviation = portal.get_by_role(
        "button", name="Desviación promedio por servicio y proyecto"
    )
    deviation.hover()
    popup = portal.locator(".eva-tone-violet .ops-eva-popup").first
    expect(popup).to_be_visible()
    deviation.focus()
    portal.keyboard.press("Escape")
    expect(popup).not_to_be_visible()
    renewals = portal.get_by_role(
        "button", name="Proyectos por renovar", exact=True
    )
    renewals.focus()
    expect(portal.locator(".eva-tone-blue .ops-eva-popup")).to_be_visible()
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    assert not problems
    Path("tmp/review-screens").mkdir(exist_ok=True)
    portal.screenshot(
        path=f"tmp/review-screens/operativa-{width}.png", full_page=True
    )


@pytest.mark.usefixtures("facturability")
def test_review_facturability_has_real_cards_and_resource_month_window(portal):
    problems = watch(portal)
    portal.goto(portal.base + "/operativa/facturabilidad/?mes=2026-09")
    expect(portal.locator(".hero")).to_contain_text("Trabajo fijo")
    expect(portal.locator(".hero")).to_contain_text("Trabajo variable")
    expect(portal.locator(".tabs")).to_contain_text("Facturabilidad por área")
    expect(portal.locator(".tabs")).not_to_contain_text(
        "KPIs de Delivery Managers"
    )
    expect(
        portal.locator(".bars,.bill-sparkline,#bill-chart-card")
    ).to_have_count(0)
    portal.goto(
        portal.base + "/operativa/facturabilidad/recurso/?mes=2026-09&ventana=3"
    )
    expect(
        portal.locator("#resource-history thead tr").last.locator("th")
    ).to_have_count(6)
    expect(portal.locator("#resource-history")).to_contain_text("Jul")
    expect(portal.locator("#resource-history")).to_contain_text("Ago")
    expect(portal.locator("#resource-history")).to_contain_text("Sep")
    assert not problems


@pytest.mark.parametrize("width", [1450, 390])
@pytest.mark.usefixtures("evas", "native_site")
def test_review_eva_pages_keep_tables_and_new_metrics(portal, width):
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/operativa/eva-1/")
    expect(portal.locator(".kp4")).not_to_contain_text("Sobrecosto")
    expect(portal.locator(".kp4")).to_contain_text("Work items abiertos")
    expect(portal.locator("#eva-table")).to_be_visible()
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    portal.screenshot(
        path=f"tmp/review-screens/eva1-{width}.png", full_page=True
    )
    portal.goto(portal.base + "/operativa/eva-3/")
    expect(portal.locator(".kp4")).to_contain_text("FTE AER")
    expect(portal.locator(".kp4")).to_contain_text("FTE T&M")
    expect(portal.locator(".kp4")).not_to_contain_text("En costo")
    portal.locator('.kp4 a[href="#eva3-renewals"]').click()
    expect(portal.locator("#eva3-renewals details")).to_have_attribute(
        "open", ""
    )
    expect(portal.locator("#eva3-projects")).to_be_visible()
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    portal.screenshot(
        path=f"tmp/review-screens/eva3-{width}.png", full_page=True
    )
    assert not problems


def test_review_resource_detail_has_totals_without_duplicate_project(
    portal, datos, monkeypatch
):
    data = {
        "ok": True,
        "mes": "2026-10",
        "jornada": 8,
        "diasHabiles": 22,
        "dias": ["2026-10-01"],
        "personas": [
            {
                "nombre": "Ana",
                "rol": "DEV",
                "banda": "B1",
                "clockifyId": "ana",
                "capacidadHoras": 176,
                "total": 5,
                "facturables": 2,
                "noFacturables": 3,
                "sobreJornada": False,
            }
        ],
        "filas": [
            {
                "nombre": "Ana",
                "rol": "DEV",
                "banda": "B1",
                "clockifyId": "ana",
                "idProyecto": "ONBOARDING TRAINING",
                "proyecto": "Onboarding Training",
                "total": 5,
                "facturables": 2,
                "noFacturables": 3,
                "daily": {"2026-10-01": 5},
            }
        ],
        "resumen": {
            "personas": 1,
            "base": 176,
            "registradas": 5,
            "facturables": 2,
            "saldo": 171,
            "conHoras": 1,
            "sobreJornada": 0,
            "utilizacion": 2.84,
        },
    }
    monkeypatch.setattr(
        "apps.portal.api.capacity_daily.build_team_capacity",
        lambda *a, **k: data,
    )
    monkeypatch.setattr(
        "apps.portal.api.capacity_daily.build_sheet_repository", lambda: None
    )
    problems = watch(portal)
    portal.set_viewport_size({"width": 390, "height": 950})
    portal.goto(
        portal.base + "/operativa/capacidad-instalada/?mes=2026-10&persona=Ana"
    )
    expect(portal.locator("#ci-person-heading")).to_have_text("Ana")
    expect(portal.locator(".ci-person-total")).to_contain_text("Facturables")
    expect(portal.locator(".ci-person-total")).to_contain_text("No facturables")
    expect(portal.locator(".ci-person-total strong")).to_have_text(
        ["5 h", "2 h", "3 h"]
    )
    expect(portal.locator(".ci-person-detail tbody th")).to_have_text(
        "Onboarding Training"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    assert not problems

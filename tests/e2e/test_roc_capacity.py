"""Consulta ROC con navegador, CSP y tamaño móvil."""

from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect

from apps.portal.models import RocClockifyEntry, RocMonthlyCapacity
from tests.e2e.conftest import watch
from tests.portal.test_roc_clockify import load

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_roc_consumption_categories_drilldown_and_residents(
    portal, datos, settings, monkeypatch, width
):
    from copy import copy

    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    run, _ = load(monkeypatch)
    run.end_date = date(2026, 10, 31)
    run.save()
    RocMonthlyCapacity.objects.update_or_create(
        month=date(2026, 10, 1),
        defaults={
            "capacity_hours": 2640,
            "resources": 15,
            "working_days": 22,
            "hours_per_day": 8,
            "source": "Calendario mensual confirmado",
        },
    )
    entry = RocClockifyEntry.objects.get()
    entry.month = date(2026, 10, 1)
    entry.entry_date = date(2026, 10, 2)
    entry.duration_seconds = 3600
    entry.save()
    additions = [
        ("training", ["Continuos Improvement"], 3600, "ROC.AMK.001"),
        ("tym", ["Monitoreo"], 7200, "TYM.EST.002"),
        ("warranty", ["Garantía"], 1800, "ROC.AMK.001"),
        ("dev", [], 1800, "IXB.OTHER.001"),
        ("resident", ["TYM"], 360000, "ROC.AMK.001"),
    ]
    for key, tags, seconds, project in additions:
        row = copy(entry)
        row.pk = None
        row.entry_id = key
        row.tags = tags
        row.duration_seconds = seconds
        row.project = project
        if key == "resident":
            row.user = "Cesar Meza Hernandez"
            row.user_id = "resident"
        row.save()
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/?servicio=ROC")
    portal.get_by_role("combobox", name="Mes del resumen ROC").select_option(
        "2026-10"
    )
    health = portal.locator("#ops-health")
    expect(health.locator(".roc-hours-group")).to_have_count(3)
    expect(
        health.locator(".is-operation .roc-hours-group-head strong")
    ).to_have_text("1 h")
    expect(
        health.locator(".is-internal .roc-hours-group-head strong")
    ).to_have_text("1 h")
    expect(
        health.locator(".is-support .roc-hours-group-head strong")
    ).to_have_text("3 h")
    expect(health.locator(".roc-consumption-total strong")).to_have_text("5 h")
    expect(
        health.locator(".is-support li").filter(has_text="Dev").locator("b")
    ).to_have_text("0.5 h")
    expect(health.locator(".is-internal")).to_contain_text("Improvement")
    expect(health.locator(".is-internal")).not_to_contain_text(
        "Internal Improvement"
    )
    assert health.locator("[style]").count() == 0
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    Path("tmp/roc-consumption").mkdir(exist_ok=True)
    health.screenshot(path=f"tmp/roc-consumption/{width}.png")
    with portal.expect_response(
        lambda response: "/screens/capacidad/roc/" in response.url
    ) as loaded:
        health.locator(".is-support a").filter(has_text="TYM").click()
    payload = loaded.value.json()
    assert payload.get("data", {}).get("ok"), payload
    expect(portal.locator("#ci-category")).to_have_value(
        "support:TYM", timeout=20000
    )
    expect(portal.locator(".ci-table")).to_contain_text("Actividad ROC")
    expect(portal.locator(".ci-table")).not_to_contain_text("Cesar Meza")
    expect(portal.locator(".ci-table tbody tr")).to_have_count(1)
    expect(portal.locator(".ci-table tbody")).to_contain_text("TYM")
    portal.locator("#ci-category").select_option("support:Dev")
    expect(portal.locator(".ci-table tbody")).to_contain_text("IXB.OTHER.001")
    expect(portal.locator(".ci-table tbody tr")).to_have_count(1)
    assert not problems


def test_roc_dashboard_uses_saved_capacity(
    portal, datos, settings, monkeypatch
):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    run, _ = load(monkeypatch)
    run.end_date = date(2026, 10, 14)
    run.save()
    RocClockifyEntry.objects.update(
        month=date(2026, 10, 1), entry_date=date(2026, 10, 1)
    )
    RocMonthlyCapacity.objects.update_or_create(
        month=date(2026, 10, 1),
        defaults={
            "capacity_hours": 2640,
            "resources": 15,
            "working_days": 22,
            "hours_per_day": 8,
            "source": "Tabla compartida por Héctor",
        },
    )
    problems = watch(portal)
    portal.goto(portal.base + "/operativa/?servicio=ROC")
    expect(
        portal.locator(".ops-roc-metrics .ops-metric").first
    ).to_contain_text("Proyectos actuales")
    expect(
        portal.locator(".roc-executive-summary .ops-metric").first
    ).not_to_contain_text(" h")
    expect(portal.locator("#ops-metrics")).not_to_contain_text(
        "Capacidad pendiente"
    )
    expect(portal.locator("#ops-capacity-title")).to_have_text("Capacidad ROC")
    expect(portal.locator("#ops-capacity")).to_contain_text(
        "Uso de la capacidad ROC"
    )
    expect(portal.locator(".capacity-detail-link")).to_have_attribute(
        "href", portal.base + "/operativa/capacidad-roc/?mes=2026-10"
    )
    portal.locator(".ops-capacity-section").screenshot(
        path="tmp/roc-capacity-widget.png"
    )
    portal.locator("#ops-capacity-select").fill("2026-01")
    expect(
        portal.locator("#ops-capacity .capacity-main-period")
    ).to_contain_text("2026-01")
    portal.locator("#ops-capacity-select").fill("2026-10")
    expect(
        portal.locator("#ops-capacity .capacity-main-period")
    ).to_contain_text("2026-10")
    portal.get_by_role("link", name="Ver capacidad ROC").click()
    expect(portal.locator("#ci-content .ci-kpis")).to_contain_text("2,640 h")
    expect(portal.locator("#ci-content .ci-kpis")).to_contain_text("2,639.75 h")
    expect(
        portal.get_by_role("heading", name="Horas del mes · 2026-10")
    ).to_be_visible()
    expect(portal.locator(".ci-table")).to_contain_text("Persona ROC")
    portal.screenshot(path="tmp/roc-capacity-planned.png", full_page=True)
    assert not problems


def test_roc_cards_remain_when_eva4_unavailable(
    portal, datos, settings, monkeypatch
):
    from django.utils import timezone

    from apps.portal.services import eva4

    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    monkeypatch.setattr(timezone, "localdate", lambda: date(2026, 1, 2))
    monkeypatch.setattr(eva4, "load_eva4", lambda *a: {"available": False})
    RocMonthlyCapacity.objects.update_or_create(
        month=date(2026, 1, 1),
        defaults={
            "capacity_hours": 2640,
            "resources": 15,
            "working_days": 22,
            "hours_per_day": 8,
            "source": "Tabla confirmada",
        },
    )
    problems = watch(portal)
    portal.goto(portal.base + "/operativa/?servicio=ROC")
    expect(portal.locator(".ops-roc-metrics .ops-metric")).to_have_count(6)
    expect(
        portal.locator(".ops-roc-metrics .ops-metric").first
    ).to_contain_text("Pendiente")
    expect(portal.locator("#ops-health")).to_contain_text(
        "Servicios y renovaciones"
    )
    expect(portal.locator("#ops-health")).to_contain_text("pendientes de EVA 4")
    assert not problems


def test_roc_summary_comparison_month_switch_and_mobile(
    portal, datos, settings, monkeypatch
):
    from apps.datastore.models import SheetSnapshot

    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    run, _ = load(monkeypatch)
    run.end_date = date(2026, 10, 31)
    run.save()
    RocMonthlyCapacity.objects.update_or_create(
        month=date(2026, 10, 1),
        defaults={
            "capacity_hours": 2640,
            "resources": 15,
            "working_days": 22,
            "hours_per_day": 8,
            "source": "Calendario de prueba",
        },
    )
    RocClockifyEntry.objects.update(
        month=date(2026, 10, 1),
        entry_date=date(2026, 10, 1),
        duration_seconds=2100 * 3600,
    )
    sheet = SheetSnapshot.objects.get(name="Servicios")
    sheet.rows = [
        [
            "ROC ID",
            "Service",
            "enero",
            "febrero",
            "marzo",
            "abril",
            "mayo",
            "junio",
            "julio",
            "agosto",
            "septiembre",
            "octubre",
        ],
        ["ROC.AMK.001", "RaaS", *([2400] * 10)],
    ]
    sheet.save()
    problems = watch(portal)
    portal.goto(portal.base + "/operativa/?servicio=ROC")
    expect(portal.locator(".roc-executive-summary .ops-metric")).to_have_count(
        6
    )
    expect(portal.locator(".roc-executive-summary")).not_to_contain_text(
        "Horas comprometidas"
    )
    expect(portal.locator(".roc-executive-summary")).to_contain_text("2,10 h")
    expect(portal.locator(".roc-executive-summary")).to_contain_text("80%")
    expect(
        portal.locator(".roc-executive-summary .ops-metric")
        .nth(2)
        .locator(".ops-value")
    ).to_have_attribute("title", "2,100 horas")
    expect(
        portal.locator(".roc-executive-summary .ops-metric").nth(4)
    ).to_contain_text("FTE del plan")
    expect(
        portal.locator(".roc-executive-summary .ops-metric").nth(5)
    ).to_contain_text("12")
    expect(portal.locator(".roc-fte-summary")).to_have_count(0)
    expect(portal.locator(".roc-service-overview")).to_contain_text(
        "Consumo de soporte por servicio"
    )
    expect(portal.locator("#ops-health")).not_to_contain_text("Comprometidas")
    expect(portal.locator(".roc-summary-chart")).to_have_count(0)
    expect(
        portal.locator(".roc-executive-summary .ops-metric").nth(1)
    ).to_contain_text("Por renovar")
    expect(portal.locator(".roc-priority-renewals")).to_be_visible()
    expect(
        portal.locator(".roc-service-overview > section").first
    ).to_contain_text("Próximas renovaciones")
    expect(
        portal.locator(".roc-service-overview > section").nth(1)
    ).to_contain_text("Consumo de soporte por servicio")
    picker = portal.get_by_role("combobox", name="Mes del resumen ROC")
    expect(portal.locator("#ops-roc-summary-period")).to_contain_text("Mes")
    expect(portal.locator("#ops-metrics")).not_to_contain_text("Consumo al")
    picker.select_option("2026-01")
    expect(
        portal.locator(".roc-executive-summary .ops-metric").nth(2)
    ).to_contain_text("0 h")
    picker.select_option("2026-10")
    portal.locator("#ops-metrics").screenshot(path="tmp/roc-summary-cards.png")
    portal.locator("#ops-health").screenshot(
        path="tmp/roc-summary-comparison.png"
    )
    portal.set_viewport_size({"width": 390, "height": 844})
    expect(portal.locator(".roc-executive-summary")).to_be_visible()
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    portal.locator("#ops-metrics").screenshot(path="tmp/roc-summary-mobile.png")
    assert not problems

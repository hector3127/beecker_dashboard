"""ROC usa las tablas, tarjetas y controles de Capacidad instalada."""

from datetime import date

import pytest
from playwright.sync_api import expect

from apps.portal.models import RocMonthlyCapacity
from tests.e2e.conftest import watch
from tests.portal.test_roc_clockify import load

pytestmark = pytest.mark.django_db(transaction=True)


def test_same_installed_components_for_roc(portal, settings, monkeypatch):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    RocMonthlyCapacity.objects.update_or_create(
        month=date(2026, 1, 1),
        defaults={
            "capacity_hours": 2640,
            "resources": 15,
            "working_days": 22,
            "hours_per_day": 8,
            "source": "Confirmada",
        },
    )
    monkeypatch.setattr(
        "apps.portal.services.roc_installed.read_team",
        lambda *a: [
            {
                "nombre": "Persona ROC",
                "clockifyId": "person",
                "rol": "ROC",
                "banda": "C3",
            }
        ],
    )
    problems = watch(portal)
    portal.goto(portal.base + "/operativa/capacidad-roc/?mes=2026-01")
    expect(portal.locator("#ci-content .ci-kpis .ci-card")).to_have_count(5)
    expect(portal.locator("#ci-content .ci-kpis")).to_contain_text("2,640 h")
    expect(portal.locator(".ci-table")).to_contain_text("Delivery Manager")
    expect(portal.locator(".ci-table")).to_contain_text("C3")
    portal.locator("#ci-search").fill("no existe")
    expect(portal.locator(".ci-table tbody tr")).to_have_count(0)
    portal.locator("#ci-search").fill("")
    portal.locator("#ci-role").select_option("ROC")
    portal.locator("#ci-band").select_option("C3")
    portal.screenshot(path="tmp/roc-installed-matrix.png", full_page=True)
    portal.get_by_role(
        "button", name="Capacidad por recurso", exact=True
    ).click()
    expect(portal.locator(".ci-resource")).to_have_count(1)
    portal.screenshot(path="tmp/roc-installed-cards.png", full_page=True)
    portal.locator('[data-resource-name="Persona ROC"]').click()
    expect(portal.locator(".ci-person-detail")).to_contain_text("ROC.AMK.001")
    expect(portal.locator(".ci-person-total")).to_contain_text("0.25 h")
    portal.get_by_role("button", name="Regresar al listado").click()
    expect(portal.locator(".ci-resource")).to_have_count(1)
    portal.set_viewport_size({"width": 390, "height": 844})
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not problems

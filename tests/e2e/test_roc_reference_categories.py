"""El desglose GSE llega a la matriz ROC y conserva Billable original."""

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from apps.datastore.models import SheetSnapshot
from apps.portal.models import RocClockifyEntry
from tests.e2e.conftest import watch
from tests.portal.test_roc_clockify import load

pytestmark = pytest.mark.django_db(transaction=True)


def test_catalog_category_and_capacity_adjustment_visible(
    portal, settings, monkeypatch
):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    RocClockifyEntry.objects.update(project="AIN.000", billable=True)
    SheetSnapshot.objects.create(
        name="CatalagoProyectos",
        synced_at=timezone.now(),
        rows=[
            ["Operaciones", "Tipo de Proyecto", "ID_Proyecto"],
            ["Proyectos", "No Facturables", "AIN.000"],
        ],
    )
    problems = watch(portal)
    portal.goto(
        portal.base
        + "/operativa/capacidad-roc/"
        + "?mes=2026-01&categoria=internal%3ANo%20facturables"
    )
    expect(portal.locator("#ci-content .ci-kpis")).to_contain_text("2,560 h")
    expect(portal.locator("#ci-content")).to_contain_text(
        "Ajuste mensual: -80 h."
    )
    expect(portal.locator("#ci-category")).to_have_value(
        "internal:No facturables"
    )
    expect(portal.locator(".ci-table tbody")).to_contain_text("AIN.000")
    expect(portal.locator(".ci-table tbody")).to_contain_text("No facturables")
    expect(portal.locator(".ci-table tbody")).to_contain_text("Facturable")
    assert not problems

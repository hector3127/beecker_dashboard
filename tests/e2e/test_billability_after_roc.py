"""ROC synchronization leaves all three November billability views ready."""

from dataclasses import asdict
from datetime import date
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.management import call_command
from playwright.sync_api import expect

from apps.portal.services import financial_results
from apps.portal.services import operational_results as store
from apps.portal.services.facturability_loader import MonthSources
from core.data_cache import bump_revision, read_revision
from tests.portal.test_views import facturable_gse

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_sync_roc_keeps_november_general_area_and_resource_views_ready(
    portal, settings, monkeypatch, enforced_csp, width
):
    from apps.portal.management.commands import sync_roc_clockify as command

    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(financial_results, "enabled", lambda: False)
    data = facturable_gse(("Ana", "DEV", "AER", 84), ("Eva", "QA", "IXB", 42))

    def prepare():
        with store.preparation_scope() as state:
            for month in range(1, 12):
                key = f"2026-{month:02d}"
                store.stage(
                    "facturability",
                    {"month": key},
                    asdict(MonthSources(key, data)),
                )
            store.publish(state, read_revision())
        return [{"ok": True}]

    def sync(*args, **kwargs):
        bump_revision()
        return SimpleNamespace(
            entry_count=12, total_seconds=3600, end_date=date(2026, 11, 27)
        )

    monkeypatch.setattr(command, "sync_roc", sync)
    monkeypatch.setattr(store, "prepare_known_periods", prepare)
    call_command("sync_roc_clockify", hasta="2026-11-27", stdout=StringIO())
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        Mock(side_effect=AssertionError("Prepared only")),
    )
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 1000})
    for suffix in ("", "area/", "recurso/"):
        portal.goto(
            portal.base + "/operativa/facturabilidad/" + suffix + "?mes=2026-11"
        )
        expect(portal.locator("body")).not_to_contain_text(
            "Facturabilidad pendiente de preparar"
        )
        expect(portal.locator("body")).not_to_contain_text(
            "Sin datos de ese mes"
        )
        if suffix == "recurso/":
            expect(portal.locator("#resource-history")).to_contain_text("Ana")
        assert portal.evaluate(
            "document.documentElement.scrollWidth <= innerWidth"
        )
    assert not errors

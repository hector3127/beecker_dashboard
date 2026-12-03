"""A job at cut 25 preserves the web's cut 27 after a source revision."""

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
from apps.portal.services.capacity_cutoff import applied_cutoff
from apps.portal.services.facturability_loader import MonthSources
from apps.portal.services.operational_details import (
    prepare_known_facturability_cuts,
)
from core.data_cache import bump_revision, read_revision
from tests.portal.test_views import facturable_gse

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_web_cut_remains_available_after_job_using_another_cut(
    portal, settings, monkeypatch, enforced_csp, width
):
    from apps.portal.management.commands import sync_roc_clockify as command

    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-27T23:00:00-06:00"
    monkeypatch.setattr(financial_results, "enabled", lambda: False)
    data = facturable_gse(("Ana", "DEV", "AER", 84), ("Eva", "QA", "IXB", 42))
    for cut in (
        "2026-11-25T23:00:00-06:00",
        settings.OPERATIONS_CAPACITY_CUTOFF,
    ):
        with applied_cutoff(cut), store.preparation_scope() as state:
            for number in range(1, 12):
                month = f"2026-{number:02d}"
                store.stage(
                    "facturability",
                    {"month": month},
                    asdict(MonthSources(month, data)),
                )
            store.publish(state, read_revision())

    def source(*args):
        bump_revision()
        return SimpleNamespace(
            entry_count=12, total_seconds=3600, end_date=date(2026, 11, 27)
        )

    monkeypatch.setattr(command, "sync_roc", source)
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        lambda month: MonthSources(month, data),
    )
    monkeypatch.setattr(
        store,
        "prepare_known_periods",
        lambda: [prepare_known_facturability_cuts()],
    )
    with applied_cutoff("2026-11-25T23:00:00-06:00"):
        call_command("sync_roc_clockify", hasta="2026-11-27", stdout=StringIO())
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        Mock(side_effect=AssertionError("Prepared reads only")),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    for suffix in ("", "area/", "recurso/"):
        portal.goto(
            portal.base
            + "/operativa/facturabilidad/"
            + suffix
            + "?periodo=mes&mes=2026-11"
        )
        expect(portal.locator("body")).not_to_contain_text(
            "Facturabilidad pendiente de preparar"
        )
        if suffix == "recurso/":
            expect(portal.locator("#resource-history")).to_contain_text("Ana")
        assert portal.evaluate(
            "document.documentElement.scrollWidth <= innerWidth"
        )

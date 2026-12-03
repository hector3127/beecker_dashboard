"""Capacity keeps its filters/export with shared or independent ROC hours."""

from datetime import date
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest
from playwright.sync_api import expect

from apps.datastore.models import ClockifyTimeEntry
from apps.datastore.services.clockify_sync import build_entry
from apps.portal.models import (
    RocClockifyEntry,
    RocMonthlyCapacity,
    RocMonthlyHours,
)
from apps.portal.services import roc_clockify
from tests.portal.test_roc_clockify import raw_entry, report

pytestmark = [pytest.mark.usefixtures("transactional_db", "enforced_csp")]


@pytest.mark.parametrize("general_seconds", [3600, None, 7200])
@pytest.mark.parametrize("width", [1450, 390])
def test_shared_and_independent_observations_render_same_hours(
    page, live_server, settings, monkeypatch, general_seconds, width
):
    settings.ROOT_URLCONF = "config.urls"
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    monkeypatch.setattr(
        "apps.portal.services.roc_installed.read_team", lambda *args: []
    )
    monkeypatch.setattr(
        "apps.portal.services.roc_installed.project_metadata", lambda: {}
    )
    raw = raw_entry()
    raw["timeInterval"]["duration"] = 3600
    if general_seconds is not None:
        general = build_entry(
            raw, date(2026, 1, 1), ZoneInfo("America/Mexico_City")
        )
        general.duration_seconds = general_seconds
        general.save()
    mapping = {"ROC.AMK.001": "RAAS"}
    monkeypatch.setattr(roc_clockify, "service_map", lambda: mapping)
    monkeypatch.setattr(
        "apps.portal.services.roc_consumption.service_map", lambda: mapping
    )
    client = Mock()
    client.post_workspace_report.return_value = report([raw])
    monkeypatch.setattr(roc_clockify, "ClockifyClient", lambda _: client)
    monkeypatch.setattr(roc_clockify, "find_group", lambda *args: "roc-group")
    roc_clockify.sync_roc("test", "workspace", date(2026, 1, 2), lambda _: None)
    assert RocMonthlyHours.objects.filter(month=date(2026, 1, 1)).exists()

    def unexpected_recalculation(*args):
        raise AssertionError("Prepared ROC observations should be read")

    monkeypatch.setattr(
        "apps.portal.services.roc_monthly_capacity.observed_month",
        unexpected_recalculation,
    )
    RocMonthlyCapacity.objects.update_or_create(
        month=date(2026, 1, 1),
        defaults={
            "working_days": 22,
            "resources": 1,
            "hours_per_day": 8,
            "capacity_hours": 176,
            "source": "Fixture confirmed capacity",
        },
    )
    observed = RocClockifyEntry.objects.get()
    assert observed.duration_seconds == 3600
    assert bool(observed.source_entry_id) == (general_seconds == 3600)
    if general_seconds is not None:
        assert (
            ClockifyTimeEntry.objects.get().duration_seconds == general_seconds
        )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_viewport_size({"width": width, "height": 950})
    page.goto(
        live_server.url + "/operativa/capacidad-roc/?mes=2026-01&ui=instalada"
    )
    expect(page.locator(".ci-table")).to_contain_text("Persona ROC")
    page.get_by_role("button", name="Capacidad por recurso", exact=True).click()
    expect(page.locator(".ci-resource")).to_have_count(1)
    page.locator('[data-resource-name="Persona ROC"]').click()
    expect(page.locator(".ci-person-detail")).to_contain_text("ROC.AMK.001")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    response = page.request.get(
        live_server.url + "/operativa/capacidad-roc/?mes=2026-01&formato=csv"
    )
    assert response.ok
    assert "1.000000" in response.text()
    assert not errors

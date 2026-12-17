"""Monthly results recover before unrelated slow or failed preparations."""

import re
from datetime import date
from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.management import call_command
from django.template.loader import render_to_string
from django.utils import timezone

from apps.datastore.models import ClockifyMonthSync, FacturabilityClose, SyncRun
from apps.portal.services import operational_details as details
from apps.portal.services import operational_results as store
from apps.portal.services import prepared_refresh
from apps.portal.services.facturability import build_month_facturability
from apps.portal.services.facturability_loader import (
    MonthSources,
    load_month_sources,
)
from core.data_cache import bump_revision, read_revision

pytestmark = pytest.mark.django_db


@pytest.fixture
def monthly(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-12-07T23:00:00-06:00"
    calculate = Mock(
        side_effect=lambda month: MonthSources(
            month, {"ok": True, "month": month}
        )
    )
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        calculate,
    )
    for month in (11, 12):
        ClockifyMonthSync.objects.create(
            month=date(2026, month, 1),
            entries_count=1,
            total_seconds=3600,
            synced_at=timezone.now(),
            run=SyncRun.objects.create(kind="manual_month", status="ok"),
        )
    return calculate


def test_new_synchronized_months_prepare_without_any_existing_metadata(monthly):
    assert details.prepare_known_facturability_cuts()["ok"]
    assert monthly.call_count == 2
    for month in ("2026-11", "2026-12"):
        assert not load_month_sources(month).error
    assert details.prepare_known_facturability_cuts()["ok"]
    assert monthly.call_count == 2


def test_requested_month_does_not_prepare_other_months(monthly):
    call_command(
        "prepare_operational_details",
        apply=True,
        month="2026-12",
        facturability_only=True,
        stdout=StringIO(),
    )
    monthly.assert_called_once_with("2026-12")
    assert not load_month_sources("2026-12").error
    assert load_month_sources("2026-11").error


def test_fast_months_are_ready_before_finance_and_survive_other_failures(
    monthly, settings, monkeypatch
):
    settings.FINANCIAL_PREPARED_ENABLED = True
    from apps.portal.services import commercial_prepared, financial_results

    FacturabilityClose.objects.create(
        month=date(2026, 1, 1),
        view="general",
        metrics={"approved": 68},
        source="approved",
    )
    before = list(FacturabilityClose.objects.values())
    revision = read_revision()

    def slow_failed_job():
        assert not load_month_sources("2026-11").error
        assert not load_month_sources("2026-12").error
        raise ValueError("Unrelated financial failure")

    monkeypatch.setattr(
        financial_results, "prepare_known_periods", slow_failed_job
    )
    monkeypatch.setattr(store, "prepare_known_periods", lambda: [])
    monkeypatch.setattr(
        commercial_prepared, "prepare_known_periods", lambda: []
    )
    failures = prepared_refresh.refresh(lambda *args: None)
    assert failures == ["Finanzas: Unrelated financial failure"]
    assert read_revision() == revision
    assert list(FacturabilityClose.objects.values()) == before
    assert not load_month_sources("2026-12").error


def test_months_refresh_again_after_source_revision_changes(monthly):
    details.prepare_known_facturability_cuts()
    bump_revision()
    assert load_month_sources("2026-12").error
    details.prepare_known_facturability_cuts()
    assert not load_month_sources("2026-12").error
    assert monthly.call_count == 4


def test_missing_month_cells_are_unknown_but_confirmed_zero_stays_zero():
    missing = build_month_facturability(
        "2026-12", {}, error="Pendiente de preparar"
    )
    zero = build_month_facturability("2026-11", {})
    html = render_to_string(
        "pages/billability.html",
        {
            "months": [zero, missing],
            "month": "2026-12",
            "selected": missing,
            "first": zero,
            "picker": {"kind": "mes", "query": "", "label": "Diciembre 2026"},
        },
    )
    table = html.split('id="bill-summary"', 1)[1].split("</table>", 1)[0]
    body = table.split("<tbody>", 1)[1]
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)
    cells = [re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S) for row in rows]
    assert [cell.strip() for cell in cells[1][1:]] == ["—"] * 16
    assert cells[0][1].strip() == "0"

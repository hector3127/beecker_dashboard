"""Nightly refresh survives month rollovers and independent source failures."""

from datetime import UTC, date, datetime, timedelta
from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps.datastore.models import ClockifyMonthSync, ClockifyTimeEntry, SyncRun
from apps.datastore.services import clockify_catalog, project_tasks_sync
from apps.portal.services import (
    commercial_prepared,
    financial_results,
    operational_details,
    operational_results,
    prepared_refresh,
)
from apps.portal.services.capacity_cutoff import applied_cutoff, source_date
from apps.portal.services.facturability_loader import MonthSources
from core.exceptions import DashboardError
from tests.clockify.test_project_views_parity import FakeClient
from tests.portal.test_commercial_prepared import NOW, payload

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def offline_mode(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.FINANCIAL_PREPARED_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = ""
    monkeypatch.setattr(
        "requests.sessions.Session.request", Mock(side_effect=AssertionError)
    )


@pytest.fixture
def local_catalog_sources(settings):
    settings.CLOCKIFY_STORE_ENABLED = True
    settings.CLOCKIFY_WORKSPACE_ID = "ws"


def month_source(month, stamp):
    return ClockifyMonthSync.objects.create(
        month=month,
        entries_count=0,
        total_seconds=0,
        synced_at=stamp,
        run=SyncRun.objects.create(kind="manual_month", status="ok"),
    )


def test_cut_date_caps_both_local_loaders_and_financial_identity(settings):
    from apps.portal.services.financial_sources import financial_loader

    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-30T23:00:00-06:00"
    with operational_results.preparation_scope():
        assert operational_results.loader()._today == date(2026, 11, 30)
    with financial_results.preparation_scope():
        assert financial_loader(Mock())._today == date(2026, 11, 30)
    previous = financial_results.identity()
    with applied_cutoff("2026-11-27T23:00:00-06:00"):
        assert financial_results.identity() != previous


def test_last_synced_date_keeps_views_available_overnight_and_over_weekend(
    settings, monkeypatch
):
    settings.CLOCKIFY_STORE_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = ""
    month_source(date(2026, 11, 1), datetime(2026, 11, 28, 5, tzinfo=UTC))
    monkeypatch.setattr(timezone, "localdate", lambda: date(2026, 11, 28))
    inputs = operational_results.identity("executive")
    assert source_date() == date(2026, 11, 27)
    monkeypatch.setattr(timezone, "localdate", lambda: date(2026, 11, 30))
    assert operational_results.identity("executive") == inputs


def test_late_november_sync_does_not_require_december_hours(settings):
    settings.CLOCKIFY_STORE_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = ""
    month_source(date(2026, 11, 1), datetime(2026, 12, 1, 8, tzinfo=UTC))
    assert source_date() == date(2026, 11, 30)


def test_default_billability_prepares_through_cut_and_keeps_explicit_requests(
    settings, monkeypatch
):
    from apps.portal.services import facturability_loader

    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-30T23:00:00-06:00"
    months = []

    def calculate(month):
        months.append(month)
        return MonthSources(month, {"ok": True})

    monkeypatch.setattr(
        facturability_loader, "_calculate_month_sources", calculate
    )
    monkeypatch.setattr(operational_details, "_prepare_investment", lambda: [])
    assert operational_details.prepare_details()["ok"]
    assert months == ["2026-11"]
    assert operational_details.prepare_details(months=["2026-12"])["ok"]
    assert months == ["2026-11", "2026-12"]


def test_aer_consumption_is_ready_before_the_executive_summary(monkeypatch):
    from apps.ejecutivo.rpc import get_aer_tym_consumption
    from apps.portal.services import (
        eva4,
        executive_operations,
        summary_inventory,
    )

    def consumption():
        operational_results.stage(
            "eva3", {}, {"items": [{"id": "AER.P.001", "burn": 12}]}
        )

    def summary():
        value = get_aer_tym_consumption(["AER.P.001"])
        assert value["items"] == [{"id": "AER.P.001", "burn": 12}]
        return {"ok": True}

    monkeypatch.setattr(operational_results, "_prepare_eva3", consumption)
    monkeypatch.setattr(executive_operations, "_prepare_operations", summary)
    monkeypatch.setattr(
        summary_inventory, "inventory_rows", lambda **kw: (None, [])
    )
    monkeypatch.setattr(
        eva4, "_calculate_eva4", lambda month: {"available": True}
    )
    operational_results.prepare()


def test_report_identity_is_published_to_catalog_before_task_sync(
    local_catalog_sources, settings
):
    settings.CLOCKIFY_STORE_ENABLED = True
    ClockifyTimeEntry.objects.create(
        entry_id="new",
        project_id="new-provider-id",
        project_name="AEC.003",
        month=date(2026, 11, 1),
        duration_seconds=3600,
    )
    clockify_catalog.sync_catalog(FakeClient(), "ws")
    ids, errors = project_tasks_sync.resolve_projects(["AEC.003_S1"])
    assert ids == ["new-provider-id"] and not errors
    clockify_catalog.save_tasks("ws", "new-provider-id", [])
    clockify_catalog.sync_catalog(FakeClient(), "ws", invalidate_tasks=False)
    assert clockify_catalog.read_tasks("ws", "new-provider-id") == []


def test_conflicting_report_names_remain_unresolved(
    local_catalog_sources, settings
):
    settings.CLOCKIFY_STORE_ENABLED = True
    for index, name in enumerate(("AEC.003", "OTHER.003")):
        ClockifyTimeEntry.objects.create(
            entry_id=f"ambiguous-{index}",
            project_id="ambiguous-provider",
            project_name=name,
            month=date(2026, 11, 1),
            duration_seconds=3600,
        )
    clockify_catalog.sync_catalog(FakeClient(), "ws")
    ids, errors = project_tasks_sync.resolve_projects(["AEC.003_S1"])
    assert ids == [] and errors


def test_existing_catalog_can_recover_before_tasks_without_remote_refresh(
    local_catalog_sources,
):
    clockify_catalog.sync_catalog(FakeClient(), "ws")
    ClockifyTimeEntry.objects.create(
        entry_id="observed-after-catalog",
        project_id="later-provider",
        project_name="AEC.003",
        month=date(2026, 11, 1),
        duration_seconds=3600,
    )
    assert project_tasks_sync.resolve_projects(["AEC.003_S1"])[1]
    assert clockify_catalog.recover_report_projects("ws") == 1
    assert project_tasks_sync.resolve_projects(["AEC.003_S1"]) == (
        ["later-provider"],
        [],
    )
    assert clockify_catalog.recover_report_projects("ws") == 0
    assert ClockifyTimeEntry.objects.get().duration_seconds == 3600


def test_task_failure_does_not_skip_commercial_quote(monkeypatch):
    from apps.datastore.management.commands import sync_datastore

    def command(name, **kwargs):
        if name == "sync_read_sources":
            raise CommandError("AEC.003_S1: missing")

    invoke = Mock(side_effect=command)
    monkeypatch.setattr(sync_datastore, "call_command", invoke)
    monkeypatch.setattr(financial_results, "enabled", lambda: True)
    result = sync_datastore.Command().sync_read_sources({"sin_azure": False})
    assert result == ["Lecturas: AEC.003_S1: missing"]
    assert invoke.call_args_list[1].args == ("sync_commercial_rates",)


def test_provider_denial_is_distinguished_from_missing_catalog(monkeypatch):
    from apps.clockify.exceptions import ClockifyRequestError

    denied = Mock(
        side_effect=ClockifyRequestError("Not allowed", status_code=403)
    )
    monkeypatch.setattr(
        project_tasks_sync.ClockifyClient, "list_project_tasks", denied
    )
    rows, error = project_tasks_sync.download("provider")
    assert rows is None
    assert "403" in error and "no tiene acceso a las tareas" in error


def test_quote_survives_daily_and_weekend_gap_in_same_month(monkeypatch):
    friday = NOW - timedelta(days=3)
    commercial_prepared.publish_rates(payload(day=friday), friday)
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    result = commercial_prepared.stored_rates(NOW.date())
    assert result["rates"]["USD"] == 1
    assert result["date"] == timezone.localtime(friday).date().isoformat()


def test_duplicate_partial_reports_are_consolidated(monkeypatch):
    monkeypatch.setattr(financial_results, "enabled", lambda: True)
    monkeypatch.setattr(operational_results, "enabled", lambda: False)
    monkeypatch.setattr(
        commercial_prepared, "prepare_known_periods", lambda: []
    )
    monkeypatch.setattr(
        financial_results,
        "prepare_known_periods",
        lambda: [{"ok": False, "error": "Missing"}] * 3,
    )
    reports = []
    assert prepared_refresh.refresh(lambda *args: reports.append(args)) == []
    assert reports.count(("Finanzas", "Missing")) == 1
    assert ("Finanzas", "Preparación terminada con pendientes.") in reports


@pytest.mark.parametrize("failed", [None, CommandError, DashboardError])
def test_nightly_command_loads_both_sources_before_one_preparation(
    monkeypatch, failed
):
    from apps.portal.management.commands import sync_dashboard

    calls = []

    def command(name, **kwargs):
        calls.append(name)
        if name not in {
            "sync_profitability_commercial",
            "prepare_profitability_control",
        }:
            assert kwargs["sin_preparar"]
        if failed and name == "sync_datastore":
            raise failed("Source failure")

    def refresh(report):
        calls.append("prepare")
        return []

    monkeypatch.setattr(sync_dashboard, "call_command", command)
    monkeypatch.setattr(sync_dashboard, "refresh", refresh)
    if failed:
        with pytest.raises(CommandError, match="Source failure"):
            call_command("sync_dashboard", stdout=StringIO())
    else:
        call_command("sync_dashboard", stdout=StringIO())
    assert calls == [
        "sync_datastore",
        "sync_profitability_commercial",
        "sync_roc_clockify",
        "prepare",
        "prepare_profitability_control",
    ]


def test_source_only_commands_do_not_prepare_between_downloads(monkeypatch):
    from types import SimpleNamespace

    from apps.datastore.management.commands.sync_datastore import Command
    from apps.portal.management.commands import sync_roc_clockify

    monkeypatch.setattr(Command, "selected_steps", lambda *args: [])
    monkeypatch.setattr(
        sync_roc_clockify,
        "sync_roc",
        lambda *args, **kwargs: SimpleNamespace(
            entry_count=0, total_seconds=0, end_date=date(2026, 11, 30)
        ),
    )
    prepare = Mock(side_effect=AssertionError("Premature preparation"))
    monkeypatch.setattr(prepared_refresh, "refresh", prepare)
    call_command("sync_datastore", sin_preparar=True, stdout=StringIO())
    call_command(
        "sync_roc_clockify",
        hasta="2026-11-30",
        sin_preparar=True,
        stdout=StringIO(),
    )
    prepare.assert_not_called()

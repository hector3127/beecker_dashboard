"""Incremental reads retain exact observations and atomic publications."""

from datetime import UTC, date, datetime, timedelta
from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.clockify.exceptions import ClockifyRequestError
from apps.portal.models import (
    RocClockifyEntry,
    RocClockifyImport,
    RocClockifyMonth,
)
from apps.portal.services import roc_clockify, roc_incremental
from apps.portal.services.inventory_hour_batch import InventoryHourBatch
from tests.portal.test_roc_clockify import catalog, raw_entry

pytestmark = pytest.mark.django_db
NOW = datetime(2026, 3, 15, 12, tzinfo=UTC)
END = date(2026, 3, 15)


@pytest.fixture
def roc(monkeypatch):
    catalog()
    remote = {
        "2026-01": [raw_entry("jan", "2026-01-02")],
        "2026-02": [raw_entry("feb", "2026-02-02")],
        "2026-03": [raw_entry("mar", "2026-03-02")],
    }
    client = Mock()

    def result(payload, summary=False):
        rows = remote[payload["dateRangeStart"][:7]]
        seconds = sum(r["timeInterval"]["duration"] for r in rows)
        body = {"totals": [{"entriesCount": len(rows), "totalTime": seconds}]}
        body.update(
            {
                "groupOne": [
                    {
                        "name": r["projectName"],
                        "duration": r["timeInterval"]["duration"],
                    }
                    for r in rows
                ]
            }
            if summary
            else {"timeentries": rows}
        )
        response = Mock(status_code=200)
        response.json.return_value = body
        return response

    client.post_workspace_report.side_effect = lambda w, p: result(p)
    client.post_workspace_summary.side_effect = lambda w, p: result(p, True)
    monkeypatch.setattr(roc_clockify, "ClockifyClient", lambda key: client)
    monkeypatch.setattr(roc_clockify, "find_group", lambda *a: "roc")
    monkeypatch.setattr(
        roc_incremental, "read_lock", lambda *a: "2026-03-01T00:00:00-06:00"
    )
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    monkeypatch.setattr(timezone, "localdate", lambda *a: NOW.date())
    return client, remote


def run_roc():
    return roc_clockify.sync_roc(
        "key", "workspace", END, lambda _: None, incremental=True
    )


def test_verified_history_is_reused_but_open_month_downloads(roc):
    client, _ = roc
    first = run_roc()
    before = list(
        RocClockifyEntry.objects.order_by("entry_id").values(
            "entry_id", "duration_seconds", "task", "billable", "service"
        )
    )
    assert RocClockifyMonth.objects.count() == 3
    client.post_workspace_report.reset_mock()
    second = run_roc()
    assert second.entry_count == first.entry_count == 3
    assert before == list(
        RocClockifyEntry.objects.order_by("entry_id").values(
            "entry_id", "duration_seconds", "task", "billable", "service"
        )
    )
    assert [
        c.args[1]["dateRangeStart"][:7]
        for c in client.post_workspace_report.call_args_list
    ] == ["2026-03"]
    assert client.post_workspace_summary.call_count == 6


def test_changed_historical_totals_and_distribution_trigger_detail(roc):
    client, remote = roc
    run_roc()
    remote["2026-01"][0]["timeInterval"]["duration"] = 1200
    # Same total, but reassigned project: summary fingerprint must detect it.
    remote["2026-02"][0]["projectName"] = "ROC.OTHER.001"
    client.post_workspace_report.reset_mock()
    run_roc()
    assert client.post_workspace_report.call_count == 3
    assert RocClockifyEntry.objects.get(entry_id="jan").duration_seconds == 1200
    assert (
        RocClockifyEntry.objects.get(entry_id="feb").project == "ROC.OTHER.001"
    )


def test_periodic_detail_detects_edits_that_preserve_totals(roc):
    client, remote = roc
    run_roc()
    RocClockifyMonth.objects.update(detailed_at=NOW - timedelta(days=8))
    remote["2026-01"][0]["description"] = "Changed without new hours"
    client.post_workspace_report.reset_mock()
    run_roc()
    assert client.post_workspace_report.call_count == 3
    assert (
        RocClockifyEntry.objects.get(entry_id="jan").description
        == "Changed without new hours"
    )


def test_reopened_history_is_not_reused(roc, monkeypatch):
    client, _ = roc
    run_roc()
    monkeypatch.setattr(roc_incremental, "read_lock", lambda *a: "")
    client.post_workspace_report.reset_mock()
    run_roc()
    assert client.post_workspace_report.call_count == 3


def test_incremental_failure_rolls_back_rows_and_month_evidence(roc):
    client, _ = roc
    first = run_roc()
    prior = list(RocClockifyMonth.objects.order_by("pk").values())
    client.post_workspace_report.side_effect = ClockifyRequestError("offline")
    with pytest.raises(ClockifyRequestError):
        run_roc()
    assert RocClockifyImport.objects.count() == 1
    assert set(
        RocClockifyEntry.objects.values_list("import_run_id", flat=True)
    ) == {first.pk}
    assert list(RocClockifyMonth.objects.order_by("pk").values()) == prior


def test_publication_failure_does_not_advance_verification(roc, monkeypatch):
    run_roc()
    before = list(RocClockifyMonth.objects.values())
    monkeypatch.setattr(
        RocClockifyEntry.objects,
        "bulk_create",
        Mock(side_effect=ValueError("publication failed")),
    )
    with pytest.raises(ValueError, match="publication failed"):
        run_roc()
    assert RocClockifyImport.objects.count() == 1
    assert list(RocClockifyMonth.objects.values()) == before


def test_full_refresh_invalidates_older_incremental_evidence(roc):
    run_roc()
    roc_clockify.sync_roc("key", "workspace", END, lambda _: None)
    assert not RocClockifyMonth.objects.exists()


def test_confirmed_local_additions_remain_separate_from_remote_manifest(roc):
    from zoneinfo import ZoneInfo

    raw = raw_entry("confirmed", "2026-01-03")
    raw["userId"] = roc_clockify.ROC_ADDITIONAL_USER_IDS[0]
    roc_clockify.build_entry(
        raw, date(2026, 1, 1), ZoneInfo("America/Mexico_City")
    ).save()
    first = run_roc()
    second = run_roc()
    assert first.entry_count == second.entry_count == 4
    assert first.total_seconds == second.total_seconds
    assert RocClockifyMonth.objects.get(month="2026-01-01").entries == 1
    assert RocClockifyEntry.objects.filter(entry_id="confirmed").count() == 1


def test_unavailable_summary_keeps_full_detail_without_reusing_old_months(roc):
    client, _ = roc
    run_roc()
    client.post_workspace_summary.side_effect = ClockifyRequestError(
        "403", status_code=403
    )
    second = run_roc()
    assert second.entry_count == 3
    assert not RocClockifyMonth.objects.exists()
    assert RocClockifyEntry.objects.count() == 3


def test_new_general_month_sync_forces_roc_detail(roc):
    from apps.datastore.models import ClockifyMonthSync, SyncRun

    client, _ = roc
    run_roc()
    ClockifyMonthSync.objects.create(
        month=date(2026, 1, 1),
        entries_count=1,
        total_seconds=901,
        synced_at=NOW,
        run=SyncRun.objects.create(kind="test", status="ok"),
    )
    client.post_workspace_report.reset_mock()
    run_roc()
    assert [
        c.args[1]["dateRangeStart"][:7]
        for c in client.post_workspace_report.call_args_list
    ] == ["2026-01", "2026-03"]


def test_backdated_cut_refreshes_partial_month_without_future_entries(roc):
    client, remote = roc
    run_roc()
    remote["2026-03"] = []
    old = roc_clockify.sync_roc(
        "key", "workspace", date(2026, 3, 1), lambda _: None, incremental=True
    )
    assert old.entry_count == 2
    assert not RocClockifyEntry.objects.filter(month="2026-03-01").exists()
    assert RocClockifyMonth.objects.get(month="2026-03-01").end_date == date(
        2026, 3, 1
    )


def metric(provider):
    return {
        "idProyecto": provider + "_S1",
        "business_base": provider,
        "scope": "S1",
        "summary_scope": "S1",
        "fechaInicio": "2026-01-02",
        "fechaFin": "2026-01-05",
    }


def batch_response(rows, expected=None):
    response = Mock(status_code=200)
    response.json.return_value = {
        "timeentries": rows,
        "totals": [
            {"entriesCount": len(rows) if expected is None else expected}
        ],
    }
    return response


def test_batch_groups_projects_and_preserves_each_original_range(monkeypatch):
    from apps.clockify.services.clockify_client import ClockifyProject

    rows = []
    for provider, day in [
        ("p1", "2026-01-02"),
        ("p1", "2026-01-10"),
        ("p2", "2026-01-03"),
    ]:
        raw = raw_entry(provider + day, day)
        raw["projectId"] = provider
        rows.append(raw)
    client = Mock()
    client.post_workspace_report.return_value = batch_response(rows)
    monkeypatch.setattr(
        "apps.portal.services.inventory_hour_batch.ClockifyClient",
        lambda key: client,
    )
    batch = InventoryHourBatch(
        [ClockifyProject("p1", "AMK.001"), ClockifyProject("p2", "AMK.002")],
        "w",
        frozenset(),
        date(2026, 1, 20),
    )
    batch.prefetch(
        [[metric("AMK.001")], [metric("AMK.002")], [metric("AMK.001")]]
    )
    assert client.post_workspace_report.call_count == 1
    assert set(
        client.post_workspace_report.call_args.args[1]["projects"]["ids"]
    ) == {"p1", "p2"}
    entries, count = batch.fetch(
        "p1", date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 5), Mock()
    )
    assert count == 0 and len(entries) == 1 and entries[0]["projectId"] == "p1"
    entries[0]["taskName"] = "modified by caller"
    assert (
        "taskName"
        not in batch.fetch(
            "p1", date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 5), Mock()
        )[0][0]
    )


@pytest.mark.parametrize(
    "bad", ["count", "foreign", "duplicate", "date", "403"]
)
def test_invalid_or_denied_batch_uses_exact_native_fallback(monkeypatch, bad):
    from apps.clockify.services.clockify_client import ClockifyProject

    raw = raw_entry("one", "2026-01-02")
    raw["projectId"] = "p"
    rows = [raw]
    if bad == "foreign":
        raw["projectId"] = "other"
    if bad == "duplicate":
        rows.append(dict(raw))
    if bad == "date":
        raw["timeInterval"]["start"] = "2025-12-31T10:00:00-06:00"
    client = Mock()
    client.post_workspace_report.return_value = batch_response(
        rows, expected=99 if bad == "count" else None
    )
    if bad == "403":
        client.post_workspace_report.return_value.status_code = 403
    monkeypatch.setattr(
        "apps.portal.services.inventory_hour_batch.ClockifyClient",
        lambda key: client,
    )
    batch = InventoryHourBatch(
        [ClockifyProject("p", "AMK.001")], "w", frozenset(), date(2026, 1, 20)
    )
    batch.prefetch([[metric("AMK.001")]])
    assert batch.failures == 1 and not batch.rows
    fallback = Mock()
    fallback.fetch_detailed_report_counted.return_value = ([{"id": "exact"}], 1)
    result = batch.fetch(
        "p", date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 5), fallback
    )
    assert result == ([{"id": "exact"}], 1)
    assert (
        batch.fetch(
            "p", date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 5), fallback
        )[1]
        == 0
    )
    fallback.fetch_detailed_report_counted.assert_called_once()


def test_nightly_output_includes_durations_even_when_a_source_fails(
    monkeypatch,
):
    from django.core.management import CommandError

    from apps.portal.management.commands import sync_dashboard

    def command(name, **kwargs):
        if name == "sync_datastore":
            raise CommandError("403 tasks")

    monkeypatch.setattr(sync_dashboard, "call_command", command)
    monkeypatch.setattr(sync_dashboard, "refresh", lambda report: [])
    out = StringIO()
    with pytest.raises(CommandError, match="403 tasks"):
        call_command("sync_dashboard", stdout=out)
    assert "sync_datastore: terminó con error en" in out.getvalue()
    assert "sync_roc_clockify: terminado en" in out.getvalue()
    assert "Actualización: tiempo total" in out.getvalue()


def test_general_clockify_reports_month_progress():
    from apps.datastore.services.clockify_sync import sync_months
    from tests.datastore.test_clockify_sync import client_with, entry, response

    progress = []
    run = sync_months(
        [date(2026, 1, 1)],
        client_with(response([entry("one", "2026-01-02T12:00:00Z")])),
        "w",
        "test",
        progress=progress.append,
    )
    assert run.status == "ok"
    assert "Clockify 1/1 · 2026-01: descargando" in progress[0]
    assert "registros guardados en" in progress[-1]


@pytest.mark.parametrize("allowed", [True, False])
def test_empty_batch_does_not_guess_zero_for_an_inaccessible_project(
    monkeypatch, allowed
):
    from apps.clockify.services.clockify_client import ClockifyProject

    client = Mock()
    client.post_workspace_report.return_value = batch_response([])
    summary = Mock(status_code=200 if allowed else 403)
    summary.json.return_value = {
        "totals": [{"entriesCount": 0, "totalTime": 0}]
    }
    client.post_workspace_summary.return_value = summary
    monkeypatch.setattr(
        "apps.portal.services.inventory_hour_batch.ClockifyClient",
        lambda key: client,
    )
    batch = InventoryHourBatch(
        [ClockifyProject("p", "AMK.001")], "w", frozenset(), date(2026, 1, 20)
    )
    batch.prefetch([[metric("AMK.001")]])
    assert bool(batch.rows) is allowed
    assert batch.summary_requests == 1
    individual = Mock()
    individual.fetch_detailed_report_counted.side_effect = ClockifyRequestError(
        "403", status_code=403
    )
    if allowed:
        assert batch.fetch(
            "p",
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 5),
            individual,
        ) == ([], 0)
    else:
        with pytest.raises(ClockifyRequestError):
            batch.fetch(
                "p",
                date(2026, 1, 1),
                date(2026, 1, 2),
                date(2026, 1, 5),
                individual,
            )

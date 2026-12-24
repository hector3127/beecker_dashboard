"""Monthly ROC observations persist without files or stale source inputs."""

from datetime import date
from io import StringIO
from unittest.mock import Mock, patch

import pytest
from django.core.management import call_command
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext

from apps.datastore.models import SheetSnapshot, SyncRun
from apps.datastore.services.clockify_sync import save_month
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.models import (
    RocClockifyEntry,
    RocMonthlyCapacity,
    RocMonthlyHours,
)
from apps.portal.services import (
    roc_clockify,
    roc_monthly_capacity,
    roc_prepared_hours,
)
from tests.portal.test_roc_clockify import load, raw_entry
from tests.portal.test_roc_consumption import add_entry

pytestmark = pytest.mark.django_db
MONTH = date(2026, 1, 1)


def test_sync_prepares_identical_observations_without_cache(monkeypatch):
    run, _ = load(monkeypatch)
    assert RocMonthlyHours.objects.filter(import_run=run, month=MONTH).exists()
    with patch.object(
        roc_prepared_hours, "read_prepared_month", return_value=None
    ):
        expected = roc_monthly_capacity.monthly_summary("2026-01")
    with (
        patch.object(
            roc_monthly_capacity, "observed_month", side_effect=AssertionError
        ),
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
        CaptureQueriesContext(connection) as queries,
    ):
        actual = roc_monthly_capacity.monthly_summary("2026-01")
    assert actual == expected
    assert not any("portal_rocclockifyentry" in q["sql"] for q in queries)
    assert actual["partial"] is True
    assert actual["cut"] == "2026-01-02"


def test_sheet_edits_invalidate_even_when_timestamp_is_unchanged(monkeypatch):
    load(monkeypatch)
    sheet = SheetSnapshot.objects.get(name="Servicios")
    original_stamp = sheet.synced_at
    sheet.rows[1][1] = "SaaS"
    sheet.save(update_fields=["rows"])
    run = RocMonthlyHours.objects.get().import_run
    assert roc_prepared_hours.read_prepared_month(MONTH, run) is None
    summary = roc_monthly_capacity.monthly_summary("2026-01")
    assert summary["consumption"]["groups"][0]["items"][0]["entries"] == 1
    assert roc_prepared_hours.prepare_months() == 1
    sheet.refresh_from_db()
    assert sheet.synced_at == original_stamp
    assert roc_prepared_hours.read_prepared_month(MONTH, run) is not None


@pytest.mark.parametrize(
    "field,value",
    [
        ("tags", ["Vacaciones"]),
        ("billable", False),
        ("duration_seconds", 1800),
        ("service", "SAAS"),
    ],
)
def test_entry_edits_invalidate_monthly_results(monkeypatch, field, value):
    load(monkeypatch)
    row = RocClockifyEntry.objects.get()
    setattr(row, field, value)
    row.save(update_fields=[field])
    run = row.import_run
    run.refresh_from_db()
    assert roc_prepared_hours.read_prepared_month(MONTH, run) is None
    expected = roc_monthly_capacity.monthly_summary("2026-01")
    roc_prepared_hours.prepare_months()
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        assert roc_monthly_capacity.monthly_summary("2026-01") == expected


@pytest.mark.parametrize(
    "method", ["model_delete", "query_delete", "query_update", "bulk_create"]
)
def test_membership_and_bulk_writers_invalidate(monkeypatch, method):
    run, _ = load(monkeypatch)
    if method == "model_delete":
        RocClockifyEntry.objects.get().delete()
    elif method == "query_delete":
        RocClockifyEntry.objects.all().delete()
    elif method == "query_update":
        RocClockifyEntry.objects.update(service="SAAS")
    else:
        previous = RocClockifyEntry.objects.get()
        previous.pk = None
        previous.entry_id = "second"
        RocClockifyEntry.objects.bulk_create([previous])
    run.refresh_from_db()
    assert roc_prepared_hours.read_prepared_month(MONTH, run) is None
    assert roc_prepared_hours.prepare_months() == 1


def test_failed_preparation_rolls_back_with_source_changes(monkeypatch):
    load(monkeypatch)
    original = roc_monthly_capacity.monthly_summary("2026-01")
    with pytest.raises(RuntimeError), transaction.atomic():
        RocClockifyEntry.objects.update(duration_seconds=7200)
        roc_prepared_hours.prepare_months()
        raise RuntimeError("publication failed")
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        assert roc_monthly_capacity.monthly_summary("2026-01") == original


def test_failed_sync_preparation_keeps_the_previous_published_cut(monkeypatch):
    run, _ = load(monkeypatch)
    original = roc_monthly_capacity.monthly_summary("2026-01")
    with (
        patch.object(
            roc_monthly_capacity, "observed_month", side_effect=RuntimeError
        ),
        pytest.raises(RuntimeError),
    ):
        roc_clockify.sync_roc(
            "secret", "workspace", date(2026, 1, 2), lambda _: None
        )
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        assert roc_monthly_capacity.monthly_summary("2026-01") == original
    assert RocMonthlyHours.objects.get().import_run_id == run.pk


@pytest.mark.parametrize(
    "name", ["Bandas/rol", "__project_classification_archive__"]
)
def test_other_classification_dependencies_invalidate(monkeypatch, name):
    run, _ = load(monkeypatch)
    from django.utils import timezone

    SheetSnapshot.objects.create(
        name=name,
        rows=[["Nuevo encabezado"]],
        row_count=1,
        synced_at=timezone.now(),
    )
    run.refresh_from_db()
    assert roc_prepared_hours.read_prepared_month(MONTH, run) is None


def test_sheet_sync_rebuilds_with_new_classification(monkeypatch):
    load(monkeypatch)
    reader = Mock()
    reader.sheet_exists.return_value = True
    reader.read_values.return_value = [
        ["ROC ID", "Service"],
        ["ROC.AMK.001", "SaaS"],
    ]
    reader.sheet_ids.return_value = {}
    sync_sheets(reader, names=["Servicios"])
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        result = roc_monthly_capacity.monthly_summary("2026-01")
    assert result["consumption"]["groups"][0]["items"][0]["entries"] == 1


def test_empty_and_uncovered_months_keep_their_meaning(monkeypatch):
    load(monkeypatch)
    RocClockifyEntry.objects.all().delete()
    roc_prepared_hours.prepare_months()
    assert roc_monthly_capacity.monthly_summary("2026-01")["actual"] == 0
    assert roc_monthly_capacity.monthly_summary("2026-02")["actual"] is None
    assert not RocMonthlyHours.objects.filter(month=date(2026, 2, 1)).exists()


def test_plan_edit_is_visible_without_repreparing_hours(monkeypatch):
    load(monkeypatch)
    RocMonthlyCapacity.objects.filter(month=MONTH).update(capacity_hours=100)
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        data = roc_monthly_capacity.monthly_summary("2026-01")
    assert data["capacity"] == 100
    assert data["difference"] == 100 - 901 / 3600


def test_command_is_explicit_idempotent_and_can_prepare_one_month(monkeypatch):
    load(monkeypatch)
    RocMonthlyHours.objects.all().delete()
    output = StringIO()
    call_command("prepare_roc_months", stdout=output)
    assert RocMonthlyHours.objects.count() == 0
    call_command(
        "prepare_roc_months", apply=True, month="2026-01", stdout=output
    )
    assert RocMonthlyHours.objects.count() == 1
    assert roc_prepared_hours.prepare_months() == 0


def test_general_refresh_preserves_the_roc_prepared_cut(monkeypatch):
    load(monkeypatch)
    original = roc_monthly_capacity.monthly_summary("2026-01")
    save_month(MONTH, [raw_entry()], SyncRun.objects.create(kind="test"))
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        assert roc_monthly_capacity.monthly_summary("2026-01") == original


def test_classification_and_population_reconcile_after_preparation(monkeypatch):
    load(monkeypatch)
    add_entry(tags=["Vacaciones"], billable=False, duration_seconds=1800)
    add_entry(tags=["TYM"], duration_seconds=3600)
    add_entry(
        user="Cesar Meza Hernandez", user_id="resident", duration_seconds=7200
    )
    before = roc_monthly_capacity.monthly_summary("2026-01")
    roc_prepared_hours.prepare_months()
    with patch.object(
        roc_monthly_capacity, "observed_month", side_effect=AssertionError
    ):
        after = roc_monthly_capacity.monthly_summary("2026-01")
    assert before == after
    assert after["actual"] == pytest.approx(901 / 3600 + 1.5)
    assert after["billable"] == pytest.approx(901 / 3600 + 1)
    assert sum(
        group["hours"] for group in after["consumption"]["groups"]
    ) == pytest.approx(after["actual"])

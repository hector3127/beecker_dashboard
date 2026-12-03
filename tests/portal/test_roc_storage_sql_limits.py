"""ROC publication stays atomic when its input exceeds SQLite SQL limits."""

import sqlite3
from contextlib import contextmanager
from datetime import date

import pytest
from django.db import connection
from django.db.models import Sum

from apps.datastore.models import ClockifyTimeEntry
from apps.portal.models import RocClockifyEntry, RocClockifyImport
from apps.portal.services.roc_entry_storage import general_values
from tests.portal.test_shared_roc_storage import MONTH, observed

pytestmark = pytest.mark.django_db


@contextmanager
def sqlite_parameter_limit():
    """Reproduce the real driver error, rather than mocking query results."""
    if connection.vendor != "sqlite":
        pytest.skip("SQLite-specific regression")
    connection.ensure_connection()
    db = connection.connection
    previous = db.setlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER, 999)
    try:
        yield
    finally:
        db.setlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER, previous)


def make_rows(count=1200):
    run = RocClockifyImport.objects.create(
        workspace_id="workspace",
        group_id="roc",
        start_date=MONTH,
        end_date=date(2026, 11, 27),
        entry_count=count,
        total_seconds=count * 901,
    )
    source = [
        ClockifyTimeEntry(
            entry_id=f"batch-{i}",
            project_id="p",
            project_name="ROC.AMK.001",
            user_id="u",
            user_name="Persona",
            tags=["Original"],
            billable=True,
            entry_date=date(2026, 11, 3),
            month=MONTH,
            duration_seconds=901,
        )
        for i in range(count)
    ]
    ClockifyTimeEntry.objects.bulk_create(source, batch_size=100)
    rows = [
        RocClockifyEntry(
            import_run=run,
            entry_id=entry.pk,
            service="ROC",
            raw={"id": entry.pk, "seconds": 901},
            **general_values(entry),
        )
        for entry in source
    ]
    return run, rows


def test_large_bulk_create_shares_all_sources_and_preserves_raw():
    run, rows = make_rows()
    with sqlite_parameter_limit():
        result = RocClockifyEntry.objects.bulk_create(rows, batch_size=250)
    assert len(result) == len(rows) == 1200
    assert (
        RocClockifyEntry.objects.filter(source_entry__isnull=False).count()
        == 1200
    )
    assert RocClockifyEntry.objects.filter(snapshot__isnull=False).count() == 0
    assert (
        RocClockifyEntry.objects.aggregate(s=Sum("duration_seconds"))["s"]
        == run.total_seconds
    )
    assert RocClockifyEntry.objects.get(entry_id="batch-1199").raw == {
        "id": "batch-1199",
        "seconds": 901,
    }
    run.refresh_from_db()
    assert run.hours_revision > 0


def test_large_bulk_conflicts_keep_original_observations():
    run, rows = make_rows()
    RocClockifyEntry.objects.bulk_create(rows[:1])
    with sqlite_parameter_limit():
        RocClockifyEntry.objects.bulk_create(
            rows, batch_size=250, ignore_conflicts=True
        )
    assert RocClockifyEntry.objects.count() == run.entry_count
    assert (
        RocClockifyEntry.objects.get(entry_id="batch-0").raw["seconds"] == 901
    )


def test_large_upsert_invalidates_both_imports():
    run, rows = make_rows()
    previous_run = RocClockifyImport.objects.create(
        workspace_id="workspace",
        group_id="roc",
        start_date=MONTH,
        end_date=date(2026, 11, 26),
        entry_count=1,
        total_seconds=901,
    )
    old = rows[-1]
    old.import_run = previous_run
    old.save()
    previous_run.refresh_from_db()
    old_revision = previous_run.hours_revision
    old.import_run = run
    with sqlite_parameter_limit():
        RocClockifyEntry.objects.bulk_create(
            rows,
            batch_size=250,
            update_conflicts=True,
            update_fields=["import_run", "source_entry", "snapshot", "service"],
            unique_fields=["entry_id"],
        )
    previous_run.refresh_from_db()
    run.refresh_from_db()
    assert previous_run.hours_revision == old_revision + 1
    assert run.hours_revision > 0
    assert RocClockifyEntry.objects.filter(import_run=run).count() == 1200


def test_late_bulk_failure_rolls_back_rows_evidence_and_revision(monkeypatch):
    _, original = observed()
    original_run = original.import_run
    original_run.refresh_from_db()
    old_revision = original_run.hours_revision
    run, rows = make_rows()
    from apps.portal.services import roc_entry_storage as storage

    touch = storage.touch_imports

    def fail(import_ids):
        touch(import_ids)
        raise ValueError("publication failed")

    monkeypatch.setattr(storage, "touch_imports", fail)
    with (
        sqlite_parameter_limit(),
        pytest.raises(ValueError, match="publication"),
    ):
        RocClockifyEntry.objects.bulk_create(rows, batch_size=250)
    assert RocClockifyEntry.objects.count() == 1
    assert RocClockifyEntry.objects.get().pk == original.pk
    original_run.refresh_from_db()
    assert original_run.hours_revision == old_revision
    run.refresh_from_db()
    assert run.raw_document_id is None
    assert run.hours_revision == 0

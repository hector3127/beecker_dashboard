"""One physical hours source, with copy-on-write for independent ROC cuts."""

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from django.db.models import Sum
from django.db.models.deletion import ProtectedError

from apps.clockify.constants import REPORT_TIMEZONE
from apps.datastore.models import ClockifyTimeEntry, SyncRun
from apps.datastore.services.clockify_sync import build_entry, save_month
from apps.portal.models import (
    RocClockifyEntry,
    RocClockifyImport,
    RocTimeEntrySnapshot,
)
from apps.portal.services.roc_entry_storage import general_values

pytestmark = pytest.mark.django_db
MONTH = date(2026, 11, 1)


def raw(seconds=901, billable=True):
    return {
        "_id": "entry",
        "projectId": "p",
        "projectName": "ROC.AMK.001",
        "userId": "u",
        "userName": "Persona",
        "taskId": "task",
        "taskName": "Desarrollo",
        "tags": [{"name": "Original"}],
        "description": "Misma observación",
        "billable": billable,
        "timeInterval": {
            "start": "2026-11-03T09:00:00-06:00",
            "end": "2026-11-03T10:00:00-06:00",
            "duration": seconds,
        },
    }


def observed(general=True, changes=None):
    entry = build_entry(raw(), MONTH, ZoneInfo(REPORT_TIMEZONE))
    if general:
        entry.save()
    run = RocClockifyImport.objects.create(
        workspace_id="workspace",
        group_id="roc",
        start_date=MONTH,
        end_date=date(2026, 11, 27),
        entry_count=1,
        total_seconds=901,
    )
    values = {**general_values(entry), **(changes or {})}
    row = RocClockifyEntry.objects.create(
        import_run=run, entry_id="entry", service="ROC", raw=raw(), **values
    )
    return entry, row


def test_equal_source_is_shared_and_raw_report_round_trips():
    entry, row = observed()
    row = RocClockifyEntry.objects.get(pk=row.pk)
    assert row.source_entry_id == entry.pk
    assert row.snapshot_id is None
    assert RocTimeEntrySnapshot.objects.count() == 0
    assert row.duration_seconds == 901
    assert row.raw == raw()


@pytest.mark.parametrize(
    "changes",
    [{"tags": ["Different"]}, {"billable": False}, {"duration_seconds": 902}],
)
def test_equal_id_is_not_enough_to_share_an_observation(changes):
    _, row = observed(changes=changes)
    assert row.source_entry_id is None
    assert row.snapshot_id is not None
    found = RocClockifyEntry.objects.get(pk=row.pk)
    for key, value in changes.items():
        assert getattr(found, key) == value


def test_roc_can_be_imported_before_the_general_source():
    _, row = observed(general=False)
    assert row.snapshot_id is not None
    assert row.duration_seconds == 901


def test_month_refresh_preserves_the_independent_roc_cut():
    _, row = observed()
    run = SyncRun.objects.create(kind="manual", status="running")
    save_month(MONTH, [raw(seconds=1800, billable=False)], run)
    found = RocClockifyEntry.objects.get(pk=row.pk)
    assert ClockifyTimeEntry.objects.get().duration_seconds == 1800
    assert found.duration_seconds == 901
    assert found.billable is True
    assert found.snapshot_id is not None
    assert found.raw == raw()


def test_identical_month_refresh_relinks_instead_of_leaving_copies():
    _, row = observed()
    save_month(MONTH, [raw()], SyncRun.objects.create(kind="manual"))
    found = RocClockifyEntry.objects.get(pk=row.pk)
    assert found.source_entry_id == "entry"
    assert found.snapshot_id is None
    assert RocTimeEntrySnapshot.objects.count() == 0


def test_missing_entry_in_new_general_report_keeps_roc_snapshot():
    _, row = observed()
    save_month(MONTH, [], SyncRun.objects.create(kind="manual"))
    assert not ClockifyTimeEntry.objects.exists()
    found = RocClockifyEntry.objects.get(pk=row.pk)
    assert found.duration_seconds == 901 and found.snapshot_id


def test_failed_replacement_rolls_back_freezing_and_general_deletion(
    monkeypatch,
):
    _, row = observed()

    def fail(*args, **kwargs):
        raise ValueError("publication failed")

    monkeypatch.setattr(ClockifyTimeEntry.objects, "bulk_create", fail)
    with pytest.raises(ValueError, match="publication"):
        save_month(MONTH, [raw()], SyncRun.objects.create(kind="manual"))
    found = RocClockifyEntry.objects.get(pk=row.pk)
    assert found.source_entry_id == "entry"
    assert found.snapshot_id is None
    assert not RocTimeEntrySnapshot.objects.exists()


def test_manual_roc_edit_does_not_edit_general_hours():
    observed()
    RocClockifyEntry.objects.update(duration_seconds=1234)
    assert ClockifyTimeEntry.objects.get().duration_seconds == 901
    assert (
        RocClockifyEntry.objects.aggregate(seconds=Sum("duration_seconds"))[
            "seconds"
        ]
        == 1234
    )


def test_unsafe_general_deletion_is_protected():
    entry, _ = observed()
    with pytest.raises(ProtectedError):
        entry.delete()


def test_direct_general_edit_cannot_change_a_published_roc_cut():
    entry, _ = observed()
    entry.duration_seconds = 1800
    with pytest.raises(ValueError, match="versioned"):
        entry.save()
    with pytest.raises(ValueError, match="versioned"):
        ClockifyTimeEntry.objects.update(billable=False)
    assert RocClockifyEntry.objects.get().duration_seconds == 901


def test_refresh_reads_projected_hours_after_an_independent_edit():
    _, row = observed()
    RocClockifyEntry.objects.filter(pk=row.pk).update(duration_seconds=4321)
    row.refresh_from_db()
    assert row.duration_seconds == 4321
    assert row.snapshot_id is not None and row.source_entry_id is None

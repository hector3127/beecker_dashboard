"""ROC keeps its confirmed monthly calendar while personnel come from HR."""

from datetime import date

import pytest

from apps.portal.models import RocClockifyEntry, RocClockifyImport
from apps.portal.services.roc_installed import installed_roc
from apps.portal.services.roc_monthly_capacity import (
    capacity_entries,
    monthly_summary,
)
from apps.portal.services.roc_prepared_hours import dependency_signature
from tests.portal.test_workforce_capacity import employee
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


def run():
    return RocClockifyImport.objects.create(
        workspace_id="w",
        group_id="g",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 15),
        entry_count=0,
        total_seconds=0,
    )


def hours(import_run, identity="one", uid="u1", day=3):
    return RocClockifyEntry.objects.create(
        import_run=import_run,
        entry_id=identity,
        user_id=uid,
        user="Ana",
        project="ROC.TEST.001",
        project_id="p1",
        entry_date=date(2026, 12, day),
        month=date(2026, 12, 1),
        duration_seconds=3600,
        billable=True,
        service="ROC",
        tags=[],
    )


def test_month_keeps_23_by_8_with_hr_headcount_including_no_hours(source):
    employee(source, department="ROC")
    employee(source, name="Second", uid="u2", department="ROC")
    employee(source, name="Development", uid="u3", department="DEVELOPMENT")
    observation = run()
    hours(observation)
    hours(observation, "other", "u3")
    summary = monthly_summary("2026-12")
    assert summary["working_days"] == 23
    assert summary["hours_per_day"] == 8
    assert summary["resources"] == 2
    assert summary["capacity"] == 2 * 23 * 8
    assert summary["actual"] == 1
    detail = installed_roc("2026-12")
    assert len(detail["personas"]) == 2
    assert sum(p["total"] for p in detail["personas"]) == 1
    assert detail["rocSummary"]["capacity"] == summary["capacity"]
    assert RocClockifyEntry.objects.count() == 2


def test_departures_and_rehire_gaps_filter_hours_without_deleting_them(source):
    p = employee(source, department="ROC")
    p.periods.update(start=date(2026, 12, 10))
    observation = run()
    hours(observation, day=3)
    hours(observation, "valid", day=11)
    assert list(
        capacity_entries("2026-12").values_list("entry_id", flat=True)
    ) == ["valid"]
    assert monthly_summary("2026-12")["capacity"] == 23 * 8


def test_hr_update_invalidates_prepared_roc_observations(source):
    before = dependency_signature()
    source.revision += 1
    source.save(update_fields=["revision"])
    assert dependency_signature() != before


def test_historical_confirmed_calendar_and_headcount_are_untouched(source):
    employee(source, department="ROC")
    summary = monthly_summary("2026-11")
    assert summary["resources"] == 16
    assert summary["capacity"] == 2688
    assert "workforce" not in summary

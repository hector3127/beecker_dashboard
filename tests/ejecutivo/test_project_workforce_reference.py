"""Personnel references never replace project roles or monetary inputs."""

from copy import deepcopy
from datetime import date, datetime

import pytest

from apps.ejecutivo.services.project_workforce_reference import (
    enrich_workforce_reference,
)
from apps.portal.services import operational_results
from apps.profitability.models import SourceSnapshot
from core.time_entries.models import TimeEntry
from tests.profitability.test_workforce_costs import entry
from tests.profitability.test_workforce_costs import hr as hr

pytestmark = pytest.mark.django_db


def selected(record):
    return TimeEntry(
        entry_id=record.pk,
        project_id="CFC.005_S2",
        resource_name="Ana Perez",
        entry_date=datetime.combine(record.entry_date, datetime.min.time()),
        duration_hours=record.duration_seconds / 3600,
        is_billable=True,
        costing_rate=999,
    )


def resource():
    return {
        "nombre": "Ana Perez",
        "posicion": "Arquitecto",
        "banda": "Z9",
        "costingRate": 999,
        "horasEstimadas": 20,
        "horasReales": 1,
    }


def test_reference_keeps_project_role_bands_costs_and_hours(hr):
    row = resource()
    before = deepcopy(row)
    metadata = enrich_workforce_reference([row], [selected(entry())])
    assert metadata["source"] == "Planilla Máster"
    reference = row.pop("planilla")
    assert row == before
    assert reference["job"] == "Dev" and reference["band"] == "B1"
    assert reference["kind"] == "current"
    assert reference["source_sheet"] == "Vigente"


def test_missing_original_entry_does_not_guess_identity_from_name(hr):
    record = entry()
    value = selected(record)
    record.delete()
    row = resource()
    enrich_workforce_reference([row], [value])
    assert row["planilla"]["reason"] == "identity_pending"


def test_multiple_clockify_ids_for_same_row_remain_pending(hr):
    one = entry()
    two = entry(user="other", identity="other")
    row = resource()
    enrich_workforce_reference([row], [selected(one), selected(two)])
    assert row["planilla"]["reason"] == "identity_pending"


def test_exact_hr_name_can_resolve_assignment_without_hours(hr):
    row = resource()
    enrich_workforce_reference([row], [])
    assert row["planilla"]["job"] == "Dev"


def test_hr_conflict_marks_band_pending_and_preserves_cost_band(hr):
    from apps.profitability.models import WorkforcePerson

    WorkforcePerson.objects.update(issues=["current_band_history_mismatch"])
    row = resource()
    enrich_workforce_reference([row], [selected(entry())])
    assert row["banda"] == "Z9"
    assert row["planilla"]["job"] == "Dev"
    assert row["planilla"]["band"] == ""
    assert row["planilla"]["band_reason"] == "band_history_conflict"


@pytest.mark.parametrize("kind", ["project_base", "project_aer"])
def test_hr_revision_invalidates_only_project_reference_preparation(hr, kind):
    params = {"project_id": "CFC.005_S2"}
    before = operational_results.identity(kind, params)["signature"]
    source = SourceSnapshot.objects.get(name__startswith="Planilla Master:")
    source.revision += 1
    source.save(update_fields=["revision"])
    after = operational_results.identity(kind, params)["signature"]
    assert after != before


def test_aer_reference_preserves_resource_hours_and_costs(hr):
    from apps.aer.services.dashboard import resource_detail

    entries = [selected(entry())]
    rows = resource_detail(entries)
    before = deepcopy(rows)
    enrich_workforce_reference(rows, entries, name_field="recurso")
    assert rows[0].pop("planilla")["job"] == "Dev"
    assert rows == before


def test_concurrent_hr_update_keeps_reference_pending(hr, monkeypatch):
    from apps.profitability.workforce_directory import WorkforceDirectory

    original = WorkforceDirectory.current

    def update(directory, uid):
        result = original(directory, uid)
        SourceSnapshot.objects.filter(pk=directory.source.pk).update(
            revision=99
        )
        return result

    monkeypatch.setattr(WorkforceDirectory, "current", update)
    row = resource()
    enrich_workforce_reference([row], [selected(entry())])
    assert row["planilla"]["reason"] == "source_changed"


def test_former_employee_has_dated_reference_without_current_job_guess(hr):
    from apps.profitability.models import EmploymentPeriod

    EmploymentPeriod.objects.update(current=False, end=date(2026, 1, 31))
    row = resource()
    enrich_workforce_reference([row], [selected(entry())])
    assert row["planilla"]["kind"] == "historical"
    assert row["planilla"]["date"] == "2026-01-10"
    assert row["planilla"]["job"] == ""
    assert row["planilla"]["job_reason"] == "historical_job_pending"
    assert row["planilla"]["band"] == "B1"


def test_failed_import_keeps_last_reference_explicitly_pending_update(hr):
    SourceSnapshot.objects.filter(name__startswith="Planilla Master:").update(
        error="Unavailable"
    )
    row = resource()
    enrich_workforce_reference([row], [selected(entry())])
    assert row["planilla"]["job"] == "Dev"
    assert row["planilla"]["update_pending"]

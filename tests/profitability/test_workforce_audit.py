"""Coverage audits do not change identities, business data or reports."""

import csv
import json
from datetime import date
from io import StringIO

import pytest
from django.core.management import call_command

from apps.datastore.models import ClockifyTimeEntry, SheetSnapshot
from apps.profitability.models import (
    AnnualRateSchedule,
    EmploymentPeriod,
    WorkforcePerson,
)
from apps.profitability.workforce import save_workforce
from apps.profitability.workforce_audit import audit_workforce
from apps.profitability.workforce_directory import WorkforceDirectory
from core.data_cache import read_revision
from tests.profitability.test_workforce_costs import entry
from tests.profitability.test_workforce_costs import hr as hr

pytestmark = pytest.mark.django_db


def test_directory_separates_current_job_from_unproven_history(hr):
    directory = WorkforceDirectory()
    assert directory.current("user-1")["job"] == "Dev"
    past = directory.at("user-1", date(2026, 1, 10))
    assert past["job"] == ""
    assert past["job_reason"] == "historical_job_pending"
    assert past["band"] == "B1"
    assert past["band_reason"] == ""
    assert directory.at("user-1", date(2025, 1, 1))["reason"] == "before_2026"


def test_directory_does_not_require_tariff_to_prove_band(hr):
    AnnualRateSchedule.objects.all().delete()
    result = WorkforceDirectory().at("user-1", date(2026, 1, 10))
    assert result["band"] == "B1" and result["band_reason"] == ""


def test_movement_preserves_previous_and_new_job(hr):
    hr["Movimientos"].append(
        [
            "Ana Perez",
            "Delivery",
            "Dev",
            "B1",
            "",
            "Operations",
            "Delivery",
            "Lead",
            "",
            "B1",
            "2026-06-01",
        ]
    )
    hr["Vigente"][1][2] = "Lead"
    save_workforce("hr", hr)
    directory = WorkforceDirectory()
    assert directory.at("user-1", date(2026, 5, 31))["job"] == "Dev"
    assert directory.at("user-1", date(2026, 6, 1))["job"] == "Lead"


def test_hours_coverage_has_exact_denominators_and_no_writes(hr, monkeypatch):
    entry(seconds=5400)
    entry(identity="unknown", user="other", seconds=3600)
    entry(identity="zero", seconds=0)
    entry(identity="old", day="2025-12-31", seconds=7200)
    revision = read_revision()
    previous = list(ClockifyTimeEntry.objects.values())
    monkeypatch.setattr(
        "requests.sessions.Session.request",
        lambda *a, **kw: pytest.fail("Audit attempted HTTP"),
    )
    result = audit_workforce(date(2026, 1, 31))
    summary = result["summary"]
    assert summary["clockify_users_with_hours"] == 2
    assert summary["identity_coverage"] == {"matched": 1, "identity_missing": 1}
    assert summary["entries"] == 2 and summary["seconds"] == 9000
    assert summary["affected_users_by_reason"]["identity_missing"] == 1
    assert any(
        i["reason"] == "clockify_name_collision"
        for i in result["structural_issues"]
    )
    assert read_revision() == revision
    assert list(ClockifyTimeEntry.objects.values()) == previous


def test_legacy_difference_includes_evidence_not_automatic_correction(hr):
    entry()
    SheetSnapshot.objects.create(
        name="Bandas/rol",
        synced_at=WorkforceDirectory().source.synced_at,
        rows=[["Nombre", "ROL", "Enero"], ["Ana Perez", "DEV", "B2"]],
    )
    result = audit_workforce(date(2026, 1, 31))
    differences = [
        r
        for r in result["exceptions"]
        if r["reason"] == "legacy_band_difference"
    ]
    assert len(differences) == 1
    assert differences[0]["evidence"][0]["hr_band"] == "B1"
    assert differences[0]["evidence"][0]["legacy_band"] == "B2"


def test_gap_rehire_and_overlap_are_not_zero_or_double_capacity(hr):
    person = WorkforceDirectory().person("user-1")
    period = person.periods.get()
    period.end, period.current = date(2026, 1, 31), False
    period.save()
    EmploymentPeriod.objects.create(
        person=person,
        source_sheet="Vigente",
        source_row=10,
        start=date(2026, 3, 1),
        current=True,
        job="Lead",
        band="B2",
        band_since=date(2026, 3, 1),
    )
    entry(day="2026-02-15")
    directory = WorkforceDirectory()
    assert directory.at("user-1", date(2026, 1, 31))["reason"] == ""
    assert (
        directory.at("user-1", date(2026, 2, 1))["reason"]
        == "employment_period_pending"
    )
    assert directory.at("user-1", date(2026, 3, 1))["band"] == "B2"
    result = audit_workforce(date(2026, 3, 31))
    assert result["summary"]["people_with_multiple_employment_periods"] == 1
    assert (
        result["summary"]["affected_users_by_reason"][
            "employment_period_pending"
        ]
        == 1
    )
    period.end = date(2026, 3, 2)
    period.save()
    assert (
        WorkforceDirectory().at("user-1", date(2026, 3, 1))["period_count"] == 2
    )
    result = audit_workforce(date(2026, 3, 31))
    assert any(
        i["reason"] == "overlapping_employment_periods"
        for i in result["structural_issues"]
    )


def test_source_revision_change_rejects_mixed_audit(hr, monkeypatch):
    revisions = iter(["before", "after"])
    monkeypatch.setattr(
        "apps.profitability.workforce_audit.read_revision",
        lambda: next(revisions),
    )
    with pytest.raises(ValueError, match="fuentes cambiaron"):
        audit_workforce(date(2026, 1, 31))


def test_command_exports_reviewable_evidence(hr, tmp_path):
    entry()
    output = StringIO()
    call_command(
        "audit_workforce",
        hasta="2026-01-31",
        salida=str(tmp_path),
        stdout=output,
    )
    assert json.loads(output.getvalue())["entries"] == 1
    report = json.loads(
        (tmp_path / "auditoria.json").read_text(encoding="utf-8")
    )
    assert report["summary"]["entries"] == 1
    assert (tmp_path / "personas.csv").is_file()
    assert (tmp_path / "pendientes.csv").is_file()
    assert (tmp_path / "resumen.md").is_file()
    for name in ("personas.csv", "pendientes.csv"):
        with (tmp_path / name).open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        assert all(len(row) == len(rows[0]) for row in rows[1:])


def test_duplicate_provider_identity_is_ambiguous(hr):
    directory = WorkforceDirectory()
    WorkforcePerson.objects.create(
        source=directory.source,
        key="another",
        name="Another Person",
        clockify_user_id="user-1",
        link_status="matched",
    )
    entry()
    assert (
        WorkforceDirectory().at("user-1", date(2026, 1, 1))["reason"]
        == "identity_ambiguous"
    )
    result = audit_workforce(date(2026, 1, 31))
    assert result["summary"]["identity_coverage"] == {"identity_ambiguous": 1}
    assert any(
        i["reason"] == "duplicate_hr_clockify_id"
        for i in result["structural_issues"]
    )


def test_entries_without_identity_are_not_counted_as_a_person(hr):
    entry(user="")
    result = audit_workforce(date(2026, 1, 31))
    assert result["summary"]["clockify_users_with_hours"] == 0
    assert result["summary"]["entries_without_user_id"] == 1
    assert result["summary"]["identity_coverage"] == {}

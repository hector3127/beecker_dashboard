"""Investment classification changes specialty only, retaining every hour."""

from datetime import date

import pytest

from apps.portal.services.investment import accumulated_investment_context
from apps.portal.services.workforce_investment import classify
from apps.profitability.models import WorkforceChange
from tests.portal.test_workforce_capacity import employee, entry
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


def record(identity="e1", day="2026-12-03", hours=2):
    return {
        "entry_id": identity,
        "resource": "Different display name",
        "project": "P.001",
        "category": "operational",
        "hours": hours,
        "day": day,
    }


def test_hr_department_is_resolved_by_entry_identity_not_display_name(source):
    employee(source)
    entry(3)
    raw = {"complete": True, "records": [record(), record("missing", hours=3)]}
    classified, notice = classify(raw)
    assert [r["specialty"] for r in classified["records"]] == [
        "Dev",
        "Sin especialidad",
    ]
    assert "1 registro" in notice
    context = accumulated_investment_context(classified, date(2026, 12, 15))
    assert context["investment"].totals.operational == 5
    assert sum(p["total"] for p in context["investment_detail"]["people"]) == 5
    assert "specialty" not in raw["records"][0]


def test_former_employee_requires_evidenced_department_and_keeps_hours(source):
    person = employee(source)
    person.periods.update(current=False, end=date(2026, 11, 30), department="")
    entry(3)
    raw = {
        "complete": True,
        "records": [
            record(day="2026-11-03"),
            record(day="2025-12-03", hours=4),
        ],
    }
    classified, _ = classify(raw)
    assert {r["specialty"] for r in classified["records"]} == {
        "Sin especialidad"
    }
    WorkforceChange.objects.create(
        person=person,
        source_sheet="Movimientos",
        source_row=3,
        kind="movement",
        status="effective",
        effective=date(2026, 10, 1),
        department="Testing",
        job="Tester",
    )
    classified, _ = classify(raw)
    assert classified["records"][0]["specialty"] == "QA"
    assert classified["records"][1]["specialty"] == "QA"
    assert sum(r["hours"] for r in classified["records"]) == 6


def test_missing_source_never_uses_old_roles(source):
    source.delete()
    classified, notice = classify({"complete": True, "records": [record()]})
    assert classified["records"][0]["specialty"] == "Sin especialidad"
    assert notice


def test_hr_revision_reclassifies_the_same_prepared_hours(source):
    person = employee(source)
    entry(3)
    raw = {"complete": True, "records": [record()]}
    before, _ = classify(raw)
    person.periods.update(department="Testing")
    source.revision += 1
    source.save(update_fields=["revision"])
    after, _ = classify(raw)
    assert before["records"][0]["specialty"] == "Dev"
    assert after["records"][0]["specialty"] == "QA"
    assert after["records"][0]["hours"] == before["records"][0]["hours"]


def test_current_specialty_remains_a_reference_for_all_accumulated_hours(
    source,
):
    employee(source)
    entry(3)
    raw = {
        "complete": True,
        "records": [record(day="2025-01-01"), record(day=None)],
    }
    classified, _ = classify(raw)
    assert {r["specialty"] for r in classified["records"]} == {"Dev"}
    assert sum(r["hours"] for r in classified["records"]) == 4


def test_page_uses_hr_without_reading_old_roster(source, monkeypatch):
    from apps.portal.views import inversion_data

    employee(source)
    entry(3)
    monkeypatch.setattr("apps.portal.views.load_eva1", lambda **kw: None)
    monkeypatch.setattr(
        "apps.portal.views._operativa_investment",
        lambda *a: {"complete": True, "records": [record()]},
    )
    monkeypatch.setattr(
        "apps.gse.services.roster.read_roster_sheet",
        lambda *a: pytest.fail("Old roster must not be read"),
    )
    context = inversion_data("2026-12")
    assert context["investment"].by_area[0].name == "Dev"
    assert "Planilla Máster" in context["investment_specialty_source"]

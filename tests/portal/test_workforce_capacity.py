"""Capacity cutover keeps HR employment, Clockify and calendar reconciled."""

from datetime import date, datetime
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.capacidad.exceptions import CapacityError
from apps.capacidad.services.team_capacity import build_team_capacity
from apps.datastore.models import ClockifyTimeEntry
from apps.portal.services import operational_results
from apps.portal.services import workforce_capacity as hr
from apps.portal.services.capacity_roster import operations_roster
from apps.portal.services.holidays import count_business_days
from apps.portal.services.operations_live import person_capacity
from apps.profitability.models import (
    EmploymentPeriod,
    SourceSnapshot,
    WorkforceChange,
    WorkforcePerson,
)

pytestmark = pytest.mark.django_db
MONTH = "2026-12"


@pytest.fixture
def source(settings):
    settings.PLANILLA_MASTER_SPREADSHEET_ID = "capacity-hr"
    settings.PLANILLA_CAPACITY_FROM_MONTH = MONTH
    return SourceSnapshot.objects.create(
        name="Planilla Master:capacity-hr",
        rows=["valid import"],
        fingerprint="valid",
        revision=1,
        synced_at=timezone.make_aware(datetime(2026, 12, 15, 12)),
    )


def employee(source, name="Ana", uid="u1", department="DEVELOPMENT", **dates):
    person = WorkforcePerson.objects.create(
        source=source,
        key=name.lower(),
        name=name,
        clockify_user_id=uid,
        link_status="matched" if uid else "unmatched",
    )
    EmploymentPeriod.objects.create(
        person=person,
        source_sheet="Vigente",
        source_row=2,
        start=date(2026, 1, 1),
        current=True,
        department=department,
        job="Developer",
        band="C1,5",
        **dates,
    )
    return person


def entry(day, uid="u1", name="Ana", identity="e1", seconds=3600):
    return ClockifyTimeEntry.objects.create(
        entry_id=identity,
        user_id=uid,
        user_name=name,
        project_id="p1",
        project_name="IXB.TEST.001",
        entry_date=date(2026, 12, day),
        month=date(2026, 12, 1),
        duration_seconds=seconds,
        billable=True,
    )


def test_hr_population_never_reads_bands_or_requires_a_rate(source):
    employee(source)
    with patch(
        "apps.portal.services.capacity_roster.read_roster_sheet",
        side_effect=AssertionError("legacy source"),
    ):
        roster = operations_roster(MONTH)
    assert len(roster) == 1
    assert roster[0]["capacity_hours"] == count_business_days(MONTH) * 8
    assert roster[0]["band"] == "C1,5"
    assert roster.metadata["name"] == "Planilla Máster"
    assert not hr.enabled("2026-11")


def test_departed_before_month_and_other_departments_do_not_enter(source):
    gone = employee(source, "Joshua")
    gone.periods.update(current=False, end=date(2026, 11, 27))
    employee(source, "Enrique", "u2", department="DELIVERY MANAGER")
    roster = hr.population(MONTH)
    assert not roster
    assert roster.metadata["excluded"][0]["name"] == "Enrique"


def test_rehire_gap_cut_and_export_use_identical_employment_days(
    source, settings
):
    from apps.portal.services.clockify_capacity import month_entries

    person = employee(source)
    person.periods.update(current=False, end=date(2026, 12, 4))
    EmploymentPeriod.objects.create(
        person=person,
        source_sheet="Vigente",
        source_row=3,
        start=date(2026, 12, 10),
        current=True,
        department="DEVELOPMENT",
        job="Developer",
        band="B2",
    )
    WorkforceChange.objects.create(
        person=person,
        source_sheet="Movimientos",
        source_row=2,
        kind="movement",
        status="effective",
        effective=date(2026, 12, 1),
        department="DEVELOPMENT",
        job="Developer",
    )
    roster = hr.population(MONTH)
    assert len(roster) == 1
    assert "2026-12-07" not in roster[0]["capacity_dates"]
    entry(3)
    entry(7, identity="gap")
    entry(11, identity="rehire")
    assert set(
        month_entries(MONTH, roster).values_list("entry_id", flat=True)
    ) == {"e1", "rehire"}
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-12-15T23:00:00-06:00"
    row = {
        "capacidadFechas": roster[0]["capacity_dates"],
        "capacidadHoras": roster[0]["capacity_hours"],
    }
    assert person_capacity(row, MONTH) == 8 * 8


def test_missing_identity_keeps_capacity_but_never_guesses_hours(source):
    employee(source, uid="")
    entry(3)
    roster = hr.population(MONTH)
    assert roster[0]["capacity_hours"] > 0
    from apps.portal.services.clockify_capacity import month_entries

    assert not month_entries(MONTH, roster).exists()
    assert roster.metadata["partial"]


def test_overlapping_employment_is_pending_not_double_counted(source):
    person = employee(source)
    EmploymentPeriod.objects.create(
        person=person,
        source_sheet="No vigente",
        source_row=4,
        start=date(2026, 1, 1),
        end=date(2026, 12, 31),
    )
    roster = hr.population(MONTH)
    assert not roster
    assert len(roster.metadata["pending"]) == 1


def test_unexecuted_movements_do_not_change_scope(source):
    person = employee(source)
    WorkforceChange.objects.create(
        person=person,
        source_sheet="Movimientos",
        source_row=2,
        kind="movement",
        status="pending",
        department="PRE-SALES",
    )
    assert hr.population(MONTH)[0]["role"] == "Dev"


def test_old_generic_movement_does_not_override_current_hr_department(source):
    person = employee(source)
    WorkforceChange.objects.create(
        person=person,
        source_sheet="Movimientos",
        source_row=2,
        kind="movement",
        status="effective",
        effective=date(2026, 1, 16),
        department="Operaciones",
        job="Old role",
    )
    assert hr.population(MONTH)[0]["role"] == "Dev"
    assert hr.population(MONTH)[0]["job"] == "Developer"


def test_effective_department_change_stops_capacity_on_transfer(source):
    person = employee(source, department="DELIVERY MANAGER")
    WorkforceChange.objects.create(
        person=person,
        source_sheet="Movimientos",
        source_row=2,
        kind="movement",
        status="effective",
        effective=date(2026, 12, 10),
        previous_department="DEVELOPMENT",
        previous_job="Dev",
        department="DELIVERY MANAGER",
        job="DM",
    )
    roster = hr.population(MONTH)
    assert roster[0]["capacity_end"] == "2026-12-09"
    assert roster[0]["capacity_hours"] == 7 * 8


def test_confirmed_capacity_exclusion_does_not_erase_hr_employment(source):
    employee(source, name="Luis Enrique Garcia Rivera")
    roster = hr.population(MONTH)
    assert roster[0]["capacity_hours"] == 0
    assert roster[0]["department"] == "DEVELOPMENT"
    assert "previamente confirmada" in roster.metadata["excluded"][0]["reason"]


def test_prepared_capacity_tracks_hr_revision_without_changing_old_months(
    source,
):
    old = operational_results.identity("capacity", {"month": "2026-10"})
    current = operational_results.identity("capacity", {"month": MONTH})
    source.revision += 1
    source.save(update_fields=["revision"])
    assert old == operational_results.identity("capacity", {"month": "2026-10"})
    assert current != operational_results.identity("capacity", {"month": MONTH})


def test_missing_hr_snapshot_fails_without_using_legacy(source):
    source.delete()
    with pytest.raises(CapacityError, match="Falta importar"):
        operations_roster(MONTH)


def test_unknown_department_is_pending_instead_of_assigned_to_operations(
    source,
):
    employee(source, department="Operaciones sin especialidad")
    roster = hr.population(MONTH)
    assert not roster
    assert roster.metadata["partial"]
    assert roster.metadata["pending"][0]["days"]


def test_duplicate_clockify_identity_never_assigns_hours_twice(source):
    from apps.portal.services.clockify_capacity import month_entries

    employee(source)
    employee(source, name="Other", uid="u1")
    entry(3)
    roster = hr.population(MONTH)
    assert len(roster) == 2
    assert all(p["identity_pending"] for p in roster)
    assert not month_entries(MONTH, roster).exists()


def test_concurrent_source_change_rejects_read(source):
    employee(source)
    roster = hr.population(MONTH)
    source.revision = 2
    source.save(update_fields=["revision"])
    with pytest.raises(CapacityError, match="cambió"):
        hr.validate(roster)


def test_range_capacity_does_not_spread_rehire_hours_over_gap(
    source, monkeypatch
):
    from apps.portal.services import capacity_range

    employee(source)
    team = {
        "resumen": {"base": 32},
        "jornada": 8,
        "personas": [
            {
                "capacidadHoras": 32,
                "capacidadFechas": [
                    "2026-12-03",
                    "2026-12-04",
                    "2026-12-10",
                    "2026-12-11",
                ],
            }
        ],
        "daily_registered": {},
        "daily_billable": {},
        "workforce": {"partial": False},
    }
    monkeypatch.setattr(
        capacity_range.operational_results, "enabled", lambda: False
    )
    monkeypatch.setattr(capacity_range.cache, "get", lambda _: team)
    result = capacity_range.range_month(
        MONTH, date(2026, 12, 7), date(2026, 12, 9)
    )
    assert result["base"] == 0
    result = capacity_range.range_month(
        MONTH, date(2026, 12, 10), date(2026, 12, 11)
    )
    assert result["base"] == 16


def test_team_hours_reconcile_with_only_hr_ids_and_valid_days(
    source, monkeypatch
):
    from apps.gse.services.catalog import Catalog

    employee(source)
    entry(3)
    entry(4, uid="outsider", name="Other", identity="out")
    monkeypatch.setattr(
        "apps.gse.services.catalog.load_catalog", lambda _: Catalog()
    )

    class Info:
        def __init__(self, reader):
            pass

        def lookup(self, project, name):
            return "", name

        def dates(self, project):
            return False, "", ""

    monkeypatch.setattr(
        "apps.capacidad.services.team_capacity.ProjectInfo", Info
    )
    result = build_team_capacity(object(), MONTH, require_sync=False)
    assert result["resumen"]["registradas"] == 1
    assert result["personas"][0]["banda"] == "C1,5"
    assert result["workforce"]["revision"] == 1


def test_facturability_uses_hr_without_legacy_roster_or_api(
    source, monkeypatch
):
    from apps.datastore.models import ClockifyMonthSync, SyncRun
    from apps.gse.services.catalog import Catalog
    from apps.portal.services.facturability_loader import read_gse_month

    employee(source)
    entry(3)
    entry(4, uid="other", name="Outsider", identity="outside")
    run = SyncRun.objects.create(kind="test")
    ClockifyMonthSync.objects.create(
        month=date(2026, 12, 1),
        run=run,
        synced_at=timezone.now(),
        entries_count=2,
        total_seconds=7200,
    )
    monkeypatch.setattr(
        "apps.gse.services.catalog.load_catalog", lambda _: Catalog()
    )

    class Info:
        def __init__(self, reader):
            pass

        def lookup(self, project, name):
            return "", name

        def dates(self, project):
            return False, "", ""

    monkeypatch.setattr(
        "apps.capacidad.services.team_capacity.ProjectInfo", Info
    )
    with (
        patch(
            "apps.portal.services.facturability_loader.get_month",
            side_effect=AssertionError("Legacy GSE"),
        ),
        patch(
            "apps.portal.services.facturability_loader.build_connection",
            side_effect=AssertionError("External connection"),
        ),
        patch(
            "apps.portal.services.capacity_roster.read_roster_sheet",
            side_effect=AssertionError("Bandas/rol"),
        ),
    ):
        result = read_gse_month(MONTH)
    assert result["ok"]
    assert result["mes"] == MONTH
    assert len(result["plantilla"]) == 1
    assert sum(row["horas"] for row in result["detalle"]) == 1
    assert result["workforce"]["revision"] == 1


def test_facturability_missing_month_is_pending_without_legacy_fallback(source):
    from apps.portal.services.facturability_loader import read_gse_month

    with patch(
        "apps.portal.services.facturability_loader.get_month",
        side_effect=AssertionError("Legacy fallback"),
    ):
        result = read_gse_month(MONTH)
    assert not result["ok"]
    assert "sincronizado" in result["error"]


def test_facturability_cache_uses_hr_revision_only_after_cutover(source):
    from apps.portal.services.facturability_loader import _month_cache_key

    before = _month_cache_key(MONTH)
    old = _month_cache_key("2026-10")
    source.revision += 1
    source.save(update_fields=["revision"])
    assert before != _month_cache_key(MONTH)
    assert old == _month_cache_key("2026-10")


def test_facturability_hr_exceptions_do_not_look_like_complete_data(source):
    from apps.portal.services.facturability_loader import read_gse_month

    value = {"ok": True, "workforce": {"partial": True}}
    with patch(
        "apps.portal.services.operations_live.live_gse", return_value=value
    ):
        result = read_gse_month(MONTH)
    assert not result["ok"]
    assert "pendientes" in result["error"]

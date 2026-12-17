"""HR imports preserve employment evidence and cannot alter legacy reports."""

from copy import deepcopy
from datetime import date
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.datastore.models import Client, Person, PersonAlias, Project
from apps.profitability.models import (
    EmploymentPeriod,
    SourceSnapshot,
    WorkforceChange,
    WorkforcePerson,
)
from apps.profitability.workforce import (
    HEADERS,
    prepare_workforce,
    save_workforce,
)
from core.data_cache import read_revision
from core.exceptions import DashboardError

pytestmark = pytest.mark.django_db


@pytest.fixture
def sheets():
    return {
        "Vigente": [
            HEADERS["Vigente"],
            ["Ána Pérez", "Delivery", "Dev", "B1", "2025-07-01", "2025-06-01"],
        ],
        "No vigente": [
            HEADERS["No vigente"],
            ["Ana Perez", "2024-01-01", "2025-01-31"],
            ["Ex Empleado", "2024-01-01", "2025-01-31"],
        ],
        "Aumentos de banda": [
            HEADERS["Aumentos de banda"],
            ["Ana Perez", "B1", "2025-07-01"],
            ["Ana Perez", "B2", "En proceso"],
        ],
        "Movimientos": [
            HEADERS["Movimientos"],
            [
                "Ana Perez",
                "QA",
                "Tester",
                "A3",
                "",
                "Operaciones",
                "Delivery",
                "Dev",
                "",
                "B1",
                "2025-07-01",
            ],
        ],
    }


def test_import_retains_rehires_and_antecedents_without_touching_legacy(sheets):
    old = Person.objects.create(
        name="Ana Perez", key="ana perez", clockify_user_id="clock-1"
    )
    revision = read_revision()
    summary = save_workforce("hr", sheets)
    assert summary["current"] == 1
    assert summary["former_periods"] == 2
    assert summary["periods_in_scope"] == 1
    assert summary["effective_changes"] == 2
    assert summary["unexecuted_changes"] == 1
    assert summary["calculation_from"] == "2026-01-01"
    employee = WorkforcePerson.objects.get(key="ana perez")
    assert employee.clockify_user_id == "clock-1"
    assert employee.periods.count() == 2
    assert employee.periods.filter(start__lt=date(2026, 1, 1)).count() == 2
    assert read_revision() == revision
    old.refresh_from_db()
    assert old.name == "Ana Perez" and old.clockify_user_id == "clock-1"
    assert Client.objects.count() == Project.objects.count() == 0


def test_repeat_import_is_idempotent_and_retains_internal_ids(sheets):
    first = save_workforce("hr", sheets)
    ids = list(
        WorkforcePerson.objects.order_by("key").values_list("pk", flat=True)
    )
    second = save_workforce("hr", sheets)
    assert first == second
    assert second["revision"] == 1
    assert (
        list(
            WorkforcePerson.objects.order_by("key").values_list("pk", flat=True)
        )
        == ids
    )
    assert EmploymentPeriod.objects.count() == 3
    assert WorkforceChange.objects.count() == 3


def test_new_clockify_identity_updates_the_independent_revision(sheets):
    save_workforce("hr", sheets)
    Person.objects.create(
        name="Ana Perez", key="ana perez", clockify_user_id="new-clockify-id"
    )
    revision = read_revision()
    result = save_workforce("hr", sheets)
    assert result["revision"] == 2
    assert (
        WorkforcePerson.objects.get(key="ana perez").clockify_user_id
        == "new-clockify-id"
    )
    assert read_revision() == revision


def test_clockify_entry_names_match_without_a_legacy_person(sheets):
    from apps.datastore.models import ClockifyTimeEntry

    ClockifyTimeEntry.objects.create(
        entry_id="entry-1",
        project_id="project-1",
        user_id="from-entry",
        user_name="  ANA   PÉREZ ",
        month=date(2026, 1, 1),
        entry_date=date(2026, 1, 10),
        duration_seconds=3600,
    )
    save_workforce("hr", sheets)
    employee = WorkforcePerson.objects.get(key="ana perez")
    assert employee.link_status == "matched"
    assert employee.clockify_user_id == "from-entry"


def test_reader_uses_read_only_credentials_and_the_explicit_workbook(
    sheets, settings, monkeypatch
):
    from unittest.mock import Mock

    from apps.profitability import workforce
    from core.sheets.repository import GoogleSheetRepository
    from tests.core.test_repository import build_service

    credentials = Mock()
    credentials.with_scopes.return_value = credentials
    monkeypatch.setattr(workforce, "get_credentials", lambda path: credentials)
    monkeypatch.setattr(
        workforce, "build_sheets_service", lambda creds: build_service(sheets)
    )
    repositories = []

    def repository(service, spreadsheet_id, cache):
        repositories.append((spreadsheet_id, cache.enabled))
        return GoogleSheetRepository(service, spreadsheet_id, cache)

    monkeypatch.setattr(workforce, "GoogleSheetRepository", repository)
    assert workforce.read_workforce("explicit-hr-book") == sheets
    assert repositories == [("explicit-hr-book", False)]
    credentials.with_scopes.assert_called_once_with(
        ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    )


@pytest.mark.parametrize(
    "state,status",
    [
        ("En pausa", "paused"),
        ("Cancelado", "cancelled"),
        ("En proceso", "pending"),
    ],
)
def test_unexecuted_changes_have_no_effective_date(sheets, state, status):
    sheets["Aumentos de banda"][2][2] = state
    save_workforce("hr", sheets)
    event = WorkforceChange.objects.get(
        source_sheet="Aumentos de banda", source_row=3
    )
    assert event.status == status and event.effective is None


@pytest.mark.parametrize(
    "problem", ["missing_tab", "headers", "date", "empty", "formula"]
)
def test_bad_input_retains_entire_last_valid_import(sheets, problem):
    save_workforce("hr", sheets)
    saved = deepcopy(SourceSnapshot.objects.get().rows)
    if problem == "missing_tab":
        del sheets["Movimientos"]
    elif problem == "headers":
        sheets["Vigente"][0] = ["Otra columna"]
    elif problem == "date":
        sheets["No vigente"][1][2] = "sin fecha"
    elif problem == "empty":
        sheets["Vigente"] = [HEADERS["Vigente"]]
    else:
        sheets["Aumentos de banda"][1][1] = "#REF!"
    with pytest.raises(DashboardError):
        save_workforce("hr", sheets)
    assert SourceSnapshot.objects.get().rows == saved
    assert SourceSnapshot.objects.get().revision == 1
    assert EmploymentPeriod.objects.filter(present=True).count() == 3


def test_ambiguous_complete_names_and_shared_ids_are_not_assigned(sheets):
    a = Person.objects.create(name="Ana Pérez", key="a", clockify_user_id="one")
    Person.objects.create(name="Ana Perez", key="b", clockify_user_id="two")
    save_workforce("hr", sheets)
    employee = WorkforcePerson.objects.get(key="ana perez")
    assert employee.link_status == "ambiguous" and not employee.clockify_user_id
    Person.objects.filter(key="b").delete()
    PersonAlias.objects.create(key="ex empleado", person=a)
    save_workforce("hr", sheets)
    assert WorkforcePerson.objects.filter(link_status="ambiguous").count() == 2


def test_removed_source_rows_remain_as_absent_evidence(sheets):
    save_workforce("hr", sheets)
    sheets["No vigente"] = [HEADERS["No vigente"]]
    summary = save_workforce("hr", sheets)
    assert summary["revision"] == 2
    assert not WorkforcePerson.objects.get(key="ex empleado").present
    assert EmploymentPeriod.objects.filter(present=False).count() == 2


def test_history_conflict_and_missing_job_are_explicit(sheets):
    sheets["Movimientos"][1][9] = "B2"
    sheets["Movimientos"][1][2] = ""
    save_workforce("hr", sheets)
    assert (
        "current_band_history_mismatch"
        in WorkforcePerson.objects.get(key="ana perez").issues
    )
    assert (
        "missing_previous_job"
        in WorkforceChange.objects.get(kind="movement").issues
    )


@pytest.mark.parametrize("band_since", ["2025-07-02", "2026-01-01"])
def test_later_dated_current_band_supersedes_older_movement_warning(
    sheets, band_since
):
    sheets["Vigente"][1][4] = band_since
    sheets["Movimientos"][1][9] = "A4"
    sheets["Aumentos de banda"] = [HEADERS["Aumentos de banda"]]
    plan = prepare_workforce(sheets)
    assert (
        "current_band_history_mismatch"
        not in plan["people"]["ana perez"]["issues"]
    )


def test_newer_conflicting_movement_still_has_warning(sheets):
    sheets["Vigente"][1][4] = "2025-06-01"
    sheets["Movimientos"][1][9] = "A4"
    sheets["Aumentos de banda"] = [HEADERS["Aumentos de banda"]]
    plan = prepare_workforce(sheets)
    assert (
        "current_band_history_mismatch" in plan["people"]["ana perez"]["issues"]
    )


def test_serial_dates_and_inclusive_2026_termination(sheets):
    sheets["No vigente"][1][2] = 46023  # 2026-01-01
    plan = prepare_workforce(sheets)
    period = next(
        p
        for p in plan["periods"]
        if not p["current"] and p["key"] == "ana perez"
    )
    assert period["end"] == date(2026, 1, 1) and period["in_scope"]


def test_command_preview_failure_and_recovery_preserve_source(
    sheets, settings, monkeypatch
):
    from apps.profitability.management.commands import sync_workforce as command

    settings.PLANILLA_MASTER_SPREADSHEET_ID = "hr"
    monkeypatch.setattr(command, "read_workforce", lambda _id: sheets)
    output = StringIO()
    call_command("sync_workforce", dry_run=True, stdout=output)
    assert not SourceSnapshot.objects.exists()
    call_command("sync_workforce", stdout=output)
    stamp = SourceSnapshot.objects.get().synced_at
    revision = read_revision()

    def fail(_id):
        raise DashboardError("Fuente no disponible")

    monkeypatch.setattr(command, "read_workforce", fail)
    with pytest.raises(CommandError):
        call_command("sync_workforce", stdout=output)
    source = SourceSnapshot.objects.get()
    assert source.error and source.synced_at == stamp
    assert EmploymentPeriod.objects.filter(present=True).count() == 3
    assert read_revision() == revision
    monkeypatch.setattr(command, "read_workforce", lambda _id: sheets)
    call_command("sync_workforce", stdout=output)
    assert not SourceSnapshot.objects.get().error


def test_nightly_sync_includes_configured_hr_and_continues_after_failure(
    settings, monkeypatch
):
    from apps.portal.management.commands import sync_dashboard as command

    settings.PLANILLA_MASTER_SPREADSHEET_ID = "hr"
    seen = []

    def run(name, **kwargs):
        seen.append(name)
        if name == "sync_workforce":
            raise CommandError("HR no disponible")

    monkeypatch.setattr(command, "call_command", run)
    monkeypatch.setattr(
        command, "refresh", lambda report: seen.append("prepare") or []
    )
    with pytest.raises(CommandError, match="HR no disponible"):
        call_command("sync_dashboard", stdout=StringIO())
    assert seen == [
        "sync_datastore",
        "sync_profitability_commercial",
        "sync_roc_clockify",
        "sync_workforce",
        "prepare",
        "prepare_profitability_control",
    ]

"""Personnel sync retains historical copies while current readers use HR."""

from datetime import date
from unittest.mock import Mock

import pytest
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.datastore.services import sheet_sync
from apps.gse.services.refresh import refresh_sheet_reads
from apps.portal.models import RocClockifyImport, RocMonthlyHours
from apps.portal.services import roc_prepared_hours
from apps.portal.services.data_dictionary import indicator_concepts
from apps.portal.services.roc_prepared_hours import dependency_signature
from tests.portal.test_workforce_capacity import employee
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


def snapshot(name, value="old"):
    return SheetSnapshot.objects.create(
        name=name,
        rows=[["Header"], [value]],
        row_count=2,
        synced_at=timezone.now(),
    )


def test_default_sync_preserves_legacy_rows_even_if_remote_sheets_are_absent(
    source, monkeypatch
):
    old = snapshot("Bandas/rol")
    salary = snapshot("Banda salarial")
    before = list(SheetSnapshot.objects.order_by("name").values())
    monkeypatch.setattr(
        sheet_sync, "STORED_SHEETS", ("Bandas/rol", "Banda salarial", "MPB")
    )
    monkeypatch.setattr(sheet_sync, "PROFITABILITY_SHEETS", ())
    repository = Mock()
    repository.sheet_ids.return_value = {"MPB": 1}
    repository.sheet_exists.side_effect = lambda name: name == "MPB"
    repository.read_values.return_value = [["ID"], ["P.001"]]
    saved = sheet_sync.sync_sheets(repository)
    assert saved == ["MPB"]
    assert (
        list(
            SheetSnapshot.objects.filter(pk__in=[old.pk, salary.pk])
            .order_by("name")
            .values()
        )
        == before
    )
    assert {c.args[0] for c in repository.read_values.call_args_list} == {"MPB"}


def test_default_keeps_initial_history_import_and_explicit_sync_compatible(
    source, monkeypatch
):
    monkeypatch.setattr(
        sheet_sync, "STORED_SHEETS", ("Bandas/rol", "Banda salarial")
    )
    monkeypatch.setattr(sheet_sync, "PROFITABILITY_SHEETS", ())
    assert set(sheet_sync.default_sheet_names()) == {
        "Bandas/rol",
        "Banda salarial",
    }
    snapshot("Bandas/rol")
    assert sheet_sync.default_sheet_names() == ("Banda salarial",)
    repository = Mock()
    repository.sheet_ids.return_value = {"Bandas/rol": 1}
    repository.sheet_exists.return_value = True
    repository.read_values.return_value = [["Header"], ["explicit update"]]
    sheet_sync.sync_sheets(repository, ["Bandas/rol"])
    assert SheetSnapshot.objects.get(name="Bandas/rol").rows[1] == [
        "explicit update"
    ]


@pytest.mark.parametrize(
    "year,expected",
    [
        (
            2025,
            {
                "Bandas/rol",
                "CatalagoProyectos",
                "GSE_Base_Control",
                "08.Base Clockify 2025",
            },
        ),
        (
            2026,
            {"CatalagoProyectos", "GSE_Base_Control", "08.Base Clockify 2026"},
        ),
        (2027, {"CatalagoProyectos"}),
    ],
)
def test_gse_refresh_uses_only_dependencies_of_requested_year(
    source, year, expected
):
    reader = Mock()
    reader.list_sheet_names.return_value = [
        "Bandas/rol",
        "CatalagoProyectos",
        "GSE_Base_Control",
        f"08.Base Clockify {year}",
    ]
    refresh_sheet_reads(reader, year)
    assert set(reader.forget_reads.call_args.args[0]) == expected


def test_roc_current_signature_ignores_legacy_roster_but_old_signature_keeps_it(
    source,
):
    old = snapshot("Bandas/rol")
    current = dependency_signature(date(2026, 12, 1))
    historical = dependency_signature(date(2026, 11, 1))
    old.rows[1] = ["changed old roster"]
    old.save(update_fields=["rows"])
    assert dependency_signature(date(2026, 12, 1)) == current
    assert dependency_signature(date(2026, 11, 1)) != historical
    source.revision += 1
    source.save(update_fields=["revision"])
    assert dependency_signature(date(2026, 12, 1)) != current


def test_dictionary_names_current_and_historical_personnel_sources(source):
    concepts = {item["name"]: item for item in indicator_concepts()}
    label = concepts["Capacidad total"]["source"]
    assert "Planilla Máster desde 2026-12" in label
    assert "Bandas/rol en periodos anteriores" in label


def test_preparing_current_roc_month_preserves_historical_observations(source):
    employee(source, department="ROC")
    run = RocClockifyImport.objects.create(
        workspace_id="w",
        group_id="g",
        start_date=date(2026, 11, 1),
        end_date=date(2026, 12, 15),
        entry_count=0,
        total_seconds=0,
    )
    assert roc_prepared_hours.prepare_months() == 2
    history = list(
        RocMonthlyHours.objects.filter(month=date(2026, 11, 1)).values()
    )
    previous = RocMonthlyHours.objects.get(
        import_run=run, month=date(2026, 12, 1)
    )
    numbers = {
        k: getattr(previous, k) for k in roc_prepared_hours.OBSERVATION_FIELDS
    }
    source.revision += 1
    source.save(update_fields=["revision"])
    assert roc_prepared_hours.prepare_months(month=date(2026, 12, 1)) == 1
    assert (
        list(RocMonthlyHours.objects.filter(month=date(2026, 11, 1)).values())
        == history
    )
    previous.refresh_from_db()
    assert {k: getattr(previous, k) for k in numbers} == numbers

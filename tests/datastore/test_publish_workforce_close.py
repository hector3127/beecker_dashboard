"""HR-backed closes keep formulas, revision confirmation and prior history."""

from copy import deepcopy
from dataclasses import asdict
from datetime import date, datetime
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from apps.datastore.management.commands import (
    publish_facturability_close as command,
)
from apps.datastore.models import (
    ClockifyMonthSync,
    ClockifyTimeEntry,
    FacturabilityClose,
    SheetSnapshot,
    SyncRun,
)
from apps.portal.services.facturability import (
    OPERATIONAL_KEYS,
    build_month_facturability,
)
from apps.portal.services.roster import apply_roster
from apps.portal.services.workforce_capacity import signature
from tests.portal.test_workforce_capacity import employee, entry
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup_month(source, settings, monkeypatch):
    settings.OPERATIONS_CAPACITY_CUTOFF = ""
    settings.OPERATIONAL_PREPARED_ENABLED = False
    monkeypatch.setattr(command.timezone, "localdate", lambda: date(2027, 1, 5))
    employee(source)
    entry(3)
    FacturabilityClose.objects.create(
        month=date(2026, 5, 1),
        view="general",
        revision=100,
        metrics={"global_percent": 67.89, "capacity": 7654.32},
        source="Histórico aprobado de prueba",
    )
    sync = ClockifyMonthSync.objects.create(
        month=date(2026, 12, 1),
        entries_count=1,
        total_seconds=3600,
        synced_at=timezone.make_aware(datetime(2027, 1, 3, 12)),
        run=SyncRun.objects.create(kind="test", status="ok"),
    )
    return sync


@pytest.fixture
def raw(setup_month, monkeypatch):
    data = {
        "ok": True,
        "mes": "2026-12",
        "capacidadInicial": True,
        "plantilla": [{"nombre": "Ana", "rol": "Dev", "capacidad_horas": 176}],
        "detalle": [
            {
                "recurso": "Ana",
                "area": "Dev",
                "servicio": "AER",
                "horas": 80.25,
                "categorias": ["Facturable"],
            },
            {
                "recurso": "Ana",
                "area": "Dev",
                "servicio": "IXB",
                "horas": 30.75,
                "categorias": ["Facturable"],
            },
            {
                "recurso": "Ana",
                "area": "Dev",
                "servicio": "AER",
                "horas": 2.5,
                "categorias": ["No facturable"],
            },
        ],
        "workforce": {
            **signature(),
            "name": "Planilla Máster",
            "partial": False,
            "pending": [],
        },
    }
    monkeypatch.setattr(
        command, "read_gse_month", lambda *a, **k: deepcopy(data)
    )
    monkeypatch.setattr(
        command,
        "build_sheet_repository",
        lambda: pytest.fail("No legacy sheet reader"),
    )
    return data


def run(**options):
    output = StringIO()
    call_command(
        "publish_facturability_close",
        "2026-12",
        fuentes_completas=True,
        stdout=output,
        **options,
    )
    return output.getvalue()


def test_publishes_both_hr_views_with_identical_formulas_and_keeps_history(raw):
    history = list(FacturabilityClose.objects.order_by("pk").values())
    run()
    close = FacturabilityClose.objects.get(
        month=date(2026, 12, 1), view="general"
    )
    expected = asdict(
        build_month_facturability(
            "2026-12",
            apply_roster(raw, raw["plantilla"]),
            scope=(OPERATIONAL_KEYS, None),
        )
    )
    expected["service_hours"] = list(expected["service_hours"])
    assert close.metrics == expected
    assert "Planilla Máster" in close.source
    assert not SheetSnapshot.objects.filter(name="Bandas/rol").exists()
    assert FacturabilityClose.objects.filter(month="2026-12-01").count() == 2
    assert (
        list(
            FacturabilityClose.objects.filter(pk__in=[r["id"] for r in history])
            .order_by("pk")
            .values()
        )
        == history
    )


def test_dry_run_exports_csv_without_publishing(raw, tmp_path, monkeypatch):
    history = list(FacturabilityClose.objects.order_by("pk").values())
    monkeypatch.setattr(
        command,
        "publish",
        lambda *a, **k: pytest.fail("No publication in dry-run"),
    )
    path = tmp_path / "review.csv"
    assert "simulación" in run(dry_run=True, csv=path)
    assert list(FacturabilityClose.objects.order_by("pk").values()) == history
    assert "Ana" in path.read_text(encoding="utf-8-sig")


def test_idempotence_and_revision_append_instead_of_overwriting(raw):
    run()
    initial = list(
        FacturabilityClose.objects.filter(month="2026-12-01")
        .order_by("pk")
        .values()
    )
    run()
    assert (
        list(
            FacturabilityClose.objects.filter(month="2026-12-01")
            .order_by("pk")
            .values()
        )
        == initial
    )
    raw["detalle"][0]["horas"] += 1
    with pytest.raises(CommandError, match="--revision"):
        run()
    assert (
        list(
            FacturabilityClose.objects.filter(month="2026-12-01")
            .order_by("pk")
            .values()
        )
        == initial
    )
    run(revision="Datos confirmados")
    assert FacturabilityClose.objects.filter(month="2026-12-01").count() == 4
    assert (
        list(
            FacturabilityClose.objects.filter(pk__in=[r["id"] for r in initial])
            .order_by("pk")
            .values()
        )
        == initial
    )


@pytest.mark.parametrize(
    "problem", ["missing", "partial", "wrong_revision", "wrong_month"]
)
def test_missing_or_incoherent_hr_never_publishes(raw, source, problem):
    history = list(FacturabilityClose.objects.order_by("pk").values())
    if problem == "missing":
        source.rows = []
        source.save(update_fields=["rows"])
    elif problem == "partial":
        raw["workforce"]["partial"] = True
    elif problem == "wrong_month":
        raw["mes"] = "2026-11"
    else:
        raw["workforce"]["revision"] += 1
    with pytest.raises(CommandError, match="Planilla"):
        run()
    assert list(FacturabilityClose.objects.order_by("pk").values()) == history


def test_partial_cutoff_is_not_a_full_month_close(raw, settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-12-15T23:00:00-06:00"
    with pytest.raises(CommandError, match="mes completo"):
        run()
    assert not FacturabilityClose.objects.filter(month="2026-12-01").exists()


@pytest.mark.parametrize("changed", ["hr", "clockify"])
def test_concurrent_changes_roll_back_both_closes(
    raw, source, setup_month, monkeypatch, changed
):
    original = command.build_specialties

    def calculate(*args):
        result = original(*args)
        if changed == "hr":
            source.revision += 1
            source.save(update_fields=["revision"])
        else:
            setup_month.total_seconds += 1
            setup_month.save(update_fields=["total_seconds"])
        return result

    monkeypatch.setattr(command, "build_specialties", calculate)
    with pytest.raises(CommandError, match="cambió"):
        run()
    assert not FacturabilityClose.objects.filter(month="2026-12-01").exists()


def test_real_hr_reader_closes_with_no_band_sheet(setup_month, monkeypatch):
    SheetSnapshot.objects.create(
        name="CatalagoProyectos",
        rows=[["Catalog header"]],
        row_count=1,
        synced_at=timezone.now(),
    )
    monkeypatch.setattr(
        command,
        "build_sheet_repository",
        lambda: pytest.fail("No remote/legacy reader"),
    )
    run()
    close = FacturabilityClose.objects.get(month="2026-12-01", view="general")
    assert close.metrics["capacity"] == 176
    assert close.metrics["variable_hours"] == 1
    assert close.metrics["global_percent"] == 0.57


def test_open_month_and_missing_confirmation_remain_blocked(raw, monkeypatch):
    monkeypatch.setattr(
        command.timezone, "localdate", lambda: date(2026, 12, 16)
    )
    with pytest.raises(CommandError, match="terminado"):
        run(dry_run=True)
    monkeypatch.setattr(command.timezone, "localdate", lambda: date(2027, 1, 5))
    with pytest.raises(CommandError, match="--fuentes-completas"):
        call_command(
            "publish_facturability_close", "2026-12", stdout=StringIO()
        )


@pytest.mark.parametrize("problem", ["count", "sync_date"])
def test_incomplete_clockify_sync_is_still_rejected(raw, setup_month, problem):
    if problem == "count":
        setup_month.entries_count = 2
    else:
        setup_month.synced_at = timezone.make_aware(datetime(2026, 12, 31, 23))
    setup_month.save()
    with pytest.raises(CommandError, match="sincronización completa"):
        run()
    assert not FacturabilityClose.objects.filter(month="2026-12-01").exists()


def test_both_close_views_remain_atomic(raw, monkeypatch):
    original = command.publish

    def publish(*args, **kwargs):
        if args[1] == "especialidad":
            raise CommandError("Prueba de publicación parcial")
        return original(*args, **kwargs)

    monkeypatch.setattr(command, "publish", publish)
    with pytest.raises(CommandError, match="parcial"):
        run()
    assert not FacturabilityClose.objects.filter(month="2026-12-01").exists()


def test_hr_without_historical_month_evidence_blocks_instead_of_guessing(
    setup_month, source
):
    source.synced_at = timezone.make_aware(datetime(2027, 1, 2, 12))
    source.save(update_fields=["synced_at"])
    SheetSnapshot.objects.create(
        name="CatalagoProyectos",
        rows=[["Header"]],
        row_count=1,
        synced_at=timezone.now(),
    )
    with pytest.raises(CommandError, match="histórica.*conciliación"):
        run()
    assert not FacturabilityClose.objects.filter(month="2026-12-01").exists()


def test_pre_transition_close_retains_its_original_source(
    raw, setup_month, monkeypatch
):
    from tests.fakes import InMemorySheetRepository

    rows = [["Nombre", "ROL", "Noviembre 2026"], ["Ana", "Dev", "B2"]]
    SheetSnapshot.objects.create(
        name="Bandas/rol",
        rows=rows,
        row_count=2,
        synced_at=timezone.now(),
    )
    monkeypatch.setattr(
        command,
        "build_sheet_repository",
        lambda: InMemorySheetRepository({"Bandas/rol": rows}),
    )
    ClockifyMonthSync.objects.create(
        month=date(2026, 11, 1),
        entries_count=1,
        total_seconds=3600,
        synced_at=setup_month.synced_at,
        run=setup_month.run,
    )
    ClockifyTimeEntry.objects.create(
        entry_id="nov",
        project_id="p1",
        user_id="u1",
        user_name="Ana",
        month=date(2026, 11, 1),
        entry_date=date(2026, 11, 3),
        duration_seconds=3600,
    )
    raw["mes"] = "2026-11"
    call_command(
        "publish_facturability_close",
        "2026-11",
        fuentes_completas=True,
        stdout=StringIO(),
    )
    assert (
        FacturabilityClose.objects.get(
            month="2026-11-01", view="general"
        ).source
        == "Clockify + GSE / Bandas/rol"
    )

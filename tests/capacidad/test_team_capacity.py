"""Capacidad del equipo: Bandas/rol + Clockify, sin la hoja Recursos."""

from datetime import date

import pytest
from django.utils import timezone

from apps.capacidad.services import team_capacity as service
from apps.capacidad.services.sheet_table import SheetTable
from apps.datastore.models import ClockifyMonthSync, ClockifyTimeEntry, SyncRun

pytestmark = pytest.mark.django_db
MONTH = "2026-10"
HEADERS = ["Nombre", "ROL", "ID Clockify", "Septiembre", "Octubre"]


def sheet(*rows):
    return SheetTable(
        headers=HEADERS, rows=[list(r) for r in rows], header_index=0
    )


def entry(index, user_id, user, project, seconds, day, billable=True, pid="p"):
    ClockifyTimeEntry.objects.create(
        entry_id=f"e{index}",
        project_id=pid,
        project_name=project,
        user_id=user_id,
        user_name=user,
        billable=billable,
        entry_date=day,
        month=date(2026, 10, 1),
        duration_seconds=seconds,
    )


@pytest.fixture
def team(monkeypatch):
    """Bandas/rol sintetica: roles, bandas vigentes, sin ID y bajas."""
    run = SyncRun.objects.create(kind="test")
    ClockifyMonthSync.objects.create(
        month=date(2026, 10, 1),
        entries_count=0,
        total_seconds=0,
        synced_at=timezone.now(),
        run=run,
    )
    table = sheet(
        ["Adolfo Cesar Vidal Espino", "Dev", "u-ana", "B2", "B2"],
        ["Sofia Katherin Jojoa Unigarro", "QA", "", "B1", "B1"],
        ["Eva Ruiz", "Dev", "u-eva", "B1", "BAJA"],
        ["Raul Mena", "Ventas", "u-raul", "B1", "B1"],
        ["Christian Javier Samano Leon", "SM", "u-zoe", "B3", "B3"],
        ["Nora Paz", "BA", "u-nora", "B1", "NA"],
        ["Ivo Sanz", "Arq", "u-ivo", "B1", ""],
    )
    monkeypatch.setattr(service, "read_sheet_table", lambda *a, **k: table)

    class Info:
        def __init__(self, reader):
            pass

        def lookup(self, project_id, name):
            return (
                ("Dora DM", "Proyecto " + project_id)
                if project_id == "AER.001"
                else ("", name)
            )

        def dates(self, project_id):
            # AER.001 existe en Azure/MPB pero solo tiene fecha de inicio
            return (
                (True, "2026-09-01", "")
                if project_id == "AER.001"
                else (False, "", "")
            )

    monkeypatch.setattr(service, "ProjectInfo", Info)
    from apps.gse.services.catalog import Catalog

    monkeypatch.setattr(
        "apps.gse.services.catalog.load_catalog", lambda _: Catalog()
    )
    monkeypatch.setattr(
        "apps.portal.services.capacity_roster.operations_roster",
        lambda month, reader: [
            {
                "name": person["nombre"],
                "role": person["rol"],
                "band": person["banda"],
                "clockify_id": person["clockifyId"],
                "capacity_hours": 176,
            }
            for person in service.read_team(reader, month)
        ],
    )


def test_only_operational_roles_with_a_valid_band_are_included(team):
    people = service.read_team(object(), MONTH)

    assert [p["nombre"] for p in people] == [
        "Adolfo Cesar Vidal Espino",
        "Sofia Katherin Jojoa Unigarro",
        "Christian Javier Samano Leon",
    ]


def test_matches_by_id_then_by_name_and_excludes_lunch(team):
    entry(1, "u-ana", "Ana P.", "AER.001", 7200, date(2026, 10, 5))
    entry(
        2,
        "u-ana",
        "Ana P.",
        "Comida",
        3600,
        date(2026, 10, 5),
        pid=service.LUNCH_PROJECT_ID,
    )
    entry(
        3,
        "x",
        "Sofia Katherin Jojoa Unigarro",
        "NYB.001",
        1800,
        date(2026, 10, 6),
        billable=False,
    )
    entry(4, "u-raul", "Raul Mena", "AER.001", 3600, date(2026, 10, 6))

    data = service.build_team_capacity(object(), MONTH)
    ana, luis = data["personas"][0], data["personas"][1]

    assert (ana["total"], ana["facturables"]) == (2.0, 2.0)
    assert (luis["total"], luis["noFacturables"]) == (0.5, 0.5)
    assert data["resumen"]["registradas"] == 2.5


def test_weekends_are_excluded_and_weekdays_keep_project_and_manager(team):
    entry(1, "u-ana", "Ana", "AER.001", 3600, date(2026, 10, 3))  # sabado

    entry(2, "u-ana", "Ana", "AER.001", 7200, date(2026, 10, 5))
    data = service.build_team_capacity(object(), MONTH)
    row = next(
        r for r in data["filas"] if r["nombre"] == "Adolfo Cesar Vidal Espino"
    )

    assert row["daily"] == {"2026-10-05": 2.0}
    assert data["resumen"]["registradas"] == 2.0
    assert (row["dm"], row["proyecto"]) == ("Dora DM", "Proyecto AER.001")
    assert len(data["dias"]) == 31


def test_concept_and_rules_follow_azure_ids_then_clockify_names(team):
    entry(1, "u-ana", "Ana", "AER.001", 3600, date(2026, 10, 5))
    entry(2, "u-ana", "Ana", "Pre-Ventas", 3600, date(2026, 10, 6), pid="v")
    entry(3, "u-ana", "Ana", "Vacaciones", 3600, date(2026, 10, 7), pid="w")
    entry(4, "u-ana", "Ana", "RAAS.XYZ.001", 3600, date(2026, 10, 8), pid="x")
    entry(5, "u-ana", "Ana", "TYM.NYB.009", 3600, date(2026, 10, 9), pid="y")

    rows = {
        r["idProyecto"]: r
        for r in service.build_team_capacity(object(), MONTH)["filas"]
        if r["nombre"] == "Adolfo Cesar Vidal Espino"
    }

    assert rows["AER.001"]["concepto"] == "Proyecto"
    assert rows["Pre-Ventas"]["concepto"] == "Pre-Ventas"
    assert rows["Pre-Ventas"]["facturable"] == "Facturable"
    assert rows["Vacaciones"]["cargabilidad"] == "No Cargable"
    assert rows["Vacaciones"]["capacidad"] == "No Afecta Capacidad"
    assert rows["RAAS.XYZ.001"]["concepto"] == ""  # ni Azure/MPB ni concepto
    assert rows["TYM.NYB.009"]["concepto"] == "Interno"  # nomenclatura NYB
    assert rows["TYM.NYB.009"]["facturable"] == "No Facturable"


def test_project_dates_fall_back_to_the_rows_first_and_last_record(team):
    entry(1, "u-ana", "Ana", "AER.001", 3600, date(2026, 10, 9))
    entry(2, "u-ana", "Ana", "AER.001", 3600, date(2026, 10, 5))
    entry(3, "u-ana", "Ana", "NYB.001", 3600, date(2026, 10, 12), pid="n")
    entry(4, "u-ana", "Ana", "NYB.001", 3600, date(2026, 10, 20), pid="n")

    rows = {
        r["idProyecto"]: r
        for r in service.build_team_capacity(object(), MONTH)["filas"]
        if r["nombre"] == "Adolfo Cesar Vidal Espino"
    }

    assert (rows["AER.001"]["inicio"], rows["AER.001"]["fin"]) == (
        "2026-09-01",  # fecha del proyecto
        "2026-10-09",  # le falta: ultimo registro de la fila
    )
    assert (rows["NYB.001"]["inicio"], rows["NYB.001"]["fin"]) == (
        "2026-10-12",
        "2026-10-20",
    )


def test_people_without_records_appear_with_zero_hours(team):
    data = service.build_team_capacity(object(), MONTH)
    zoe = [
        r
        for r in data["filas"]
        if r["nombre"] == "Christian Javier Samano Leon"
    ]

    assert len(zoe) == 1 and zoe[0]["total"] == 0 and zoe[0]["idProyecto"] == ""
    assert data["resumen"]["personas"] == 3
    assert data["resumen"]["conHoras"] == 0


def test_indicators_use_people_days_and_workday(team):
    entry(1, "u-ana", "Ana", "AER.001", 3600 * 200, date(2026, 10, 5))

    data = service.build_team_capacity(object(), MONTH, workday=8.0)
    summary = data["resumen"]

    assert data["diasHabiles"] == 22  # octubre 2026, sin festivos de Mexico
    assert summary["base"] == 3 * 22 * 8
    assert summary["saldo"] == summary["base"] - 200
    assert summary["utilizacion"] == round(200 / 528 * 100, 2)
    assert summary["sobreJornada"] == 1


def test_missing_month_uses_last_band_and_preserves_leavers(team):
    people = service.read_team(object(), "2026-11")
    assert [p["nombre"] for p in people] == [
        "Adolfo Cesar Vidal Espino",
        "Sofia Katherin Jojoa Unigarro",
        "Christian Javier Samano Leon",
    ]
    assert people[0]["banda"] == "B2"


def test_band_fallback_is_chronological_and_never_future():
    from apps.capacidad.services.capacity_base import find_band_column

    table = SheetTable(
        headers=["Nombre", "Diciembre 2026", "Septiembre 2026", "2026-10"],
        rows=[],
        header_index=0,
    )
    assert find_band_column(table, "2026-11").index == 3
    assert find_band_column(table, "2026-08").index == -1
    assert find_band_column(table, "2026-09").index == 2


def test_range_mode_counts_weekends_and_excludes_lunch_and_other_people(team):
    entry(
        100,
        "u-ana",
        "Adolfo Cesar Vidal Espino",
        "AER.001",
        3600,
        date(2026, 10, 3),
    )
    entry(
        101,
        "u-ana",
        "Adolfo Cesar Vidal Espino",
        "Comida",
        7200,
        date(2026, 10, 3),
        pid=service.LUNCH_PROJECT_ID,
    )
    entry(102, "u-raul", "Raul Mena", "AER.001", 14400, date(2026, 10, 3))
    monthly = service.build_team_capacity(object(), MONTH)
    ranged = service.build_team_capacity(
        object(), MONTH, include_nonworking_days=True
    )
    assert monthly["resumen"]["registradas"] == 0
    assert ranged["daily_registered"] == {"2026-10-03": 1}
    assert ranged["resumen"]["base"] == monthly["resumen"]["base"]


def test_executive_facturability_reconciles_with_installed_capacity(
    team, monkeypatch
):
    from django.core.cache import cache

    from apps.portal.services import capacity_range, executive_operations

    cache.clear()
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 18)
    )
    monkeypatch.setattr(
        capacity_range, "build_sheet_repository", lambda: object()
    )
    monkeypatch.setattr(
        executive_operations,
        "bounds",
        lambda: (date(2026, 10, 1), date(2026, 10, 31)),
    )
    entry(
        120,
        "u-ana",
        "Adolfo Cesar Vidal Espino",
        "AER.001",
        8 * 3600,
        date(2026, 10, 1),
    )
    entry(
        121,
        "u-zoe",
        "Christian Javier Samano Leon",
        "Interno",
        2 * 3600,
        date(2026, 10, 2),
        billable=False,
    )
    entry(
        122,
        "u-ana",
        "Adolfo Cesar Vidal Espino",
        "AER.001",
        4 * 3600,
        date(2026, 10, 3),
    )
    entry(
        123,
        "u-ana",
        "Adolfo Cesar Vidal Espino",
        "Comida",
        7 * 3600,
        date(2026, 10, 1),
        pid=service.LUNCH_PROJECT_ID,
    )
    entry(124, "u-raul", "Raul Mena", "AER.001", 9 * 3600, date(2026, 10, 1))
    installed = service.build_team_capacity(object(), MONTH)["resumen"]
    metrics = executive_operations.installed_capacity_metrics(prepare=True)
    facturability = executive_operations.global_facturability(metrics=metrics)
    assert metrics["facturability_capacity"] == installed["base"]
    assert (
        metrics["facturability_consumed_hours"]
        == installed["registradas"]
        == 10
    )
    assert (
        facturability["facturability_billable_hours"]
        == installed["facturables"]
        == 8
    )
    assert facturability["facturability"] == round(
        8 / installed["base"] * 100, 2
    )
    assert facturability["facturability_partial"] is False
    # El rango parcial mantiene exactamente las mismas personas y exclusiones.
    monkeypatch.setattr(
        executive_operations,
        "bounds",
        lambda: (date(2026, 10, 2), date(2026, 10, 3)),
    )
    partial = executive_operations.installed_capacity_metrics()
    assert partial["facturability_consumed_hours"] == 2
    assert partial["capacity_billable_hours"] == 0
    assert partial["facturability_pending_months"] == []
    cache.clear()

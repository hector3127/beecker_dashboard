"""HR replaces only the personnel source of the legacy assignment engine."""

from datetime import date

import pytest
from django.core.cache import cache

from apps.capacidad.services.orchestrator import load_capacity_base
from apps.datastore.models import Person, PersonAlias
from apps.portal.schemas import CapacityFilters
from apps.portal.services.capacity import build_capacity_view
from apps.portal.services.capacity_loader import load_capacity
from apps.profitability.models import EmploymentPeriod
from tests.fakes import InMemorySheetRepository
from tests.portal.test_workforce_capacity import employee
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db
TODAY = date(2026, 12, 16)


def sheets(name="Ana"):
    return {
        "Recursos": [
            [
                "Proyecto",
                "Nombre del recurso",
                "Concepto",
                "Tipo recurso",
                "Horas diarias",
                "Horas Estimadas",
            ],
            ["P.001", name, "Proyecto", "Empleado", 4, 64],
            ["", name, "Interno", "Becario", 2, 20],
        ],
        "Proyectos": [["ID_Proyecto", "Nombre"], ["P.001", "Proyecto"]],
        "Bandas/rol": [
            ["Nombre", "ROL", "Diciembre 2026", "Noviembre 2026"],
            [name, "Dev", "C1,5", "OLD"],
        ],
    }


def load(data=None, month="2026-12"):
    return load_capacity_base(
        lambda: InMemorySheetRepository(data or sheets()), month, TODAY
    )


def test_same_population_keeps_rows_rules_calendar_and_all_arithmetic(
    source, settings
):
    employee(source)
    new = load()
    settings.PLANILLA_MASTER_SPREADSHEET_ID = ""
    old = load()
    assert new["filas"] == old["filas"]
    assert new["fuentes"] == ["Recursos", "Planilla Máster", "Azure DevOps"]
    filters = CapacityFilters("2026-12", 8)
    assert build_capacity_view(new, filters) == build_capacity_view(
        {**old, "bandaColumna": new["bandaColumna"]}, filters
    )
    assert new["filas"][1]["tipo"] == "Becario"
    assert new["filas"][1]["regla"] == old["filas"][1]["regla"]


def test_new_month_does_not_read_old_roster(source):
    employee(source)
    data = sheets()
    del data["Bandas/rol"]
    result = load(data)
    assert result["ok"]
    assert result["personas"][0]["banda"] == "C1,5"
    assert result["personas"][0]["puesto"] == "Developer"


def test_all_hr_departments_and_unassigned_people_remain_in_scope(source):
    employee(source)
    employee(
        source, name="Delivery Manager", uid="dm", department="DELIVERY MANAGER"
    )
    p = employee(source, name="Alta parcial", uid="new")
    p.periods.update(start=date(2026, 12, 10))
    result = load()
    assert {p["nombre"] for p in result["personas"]} == {
        "Ana",
        "Delivery Manager",
        "Alta parcial",
    }
    assert len(result["filas"]) == 4
    view = build_capacity_view(result, CapacityFilters("2026-12", 8))
    assert view.resources == 3
    assert view.base_hours == 3 * view.workdays * 8


def test_confirmed_departure_excluded_unknown_assignment_retains_its_hours(
    source,
):
    employee(source)
    former = employee(source, name="Former", uid="old")
    former.periods.update(current=False, end=date(2026, 11, 30))
    data = sheets()
    data["Recursos"].extend(
        [
            ["P.002", "Former", "Proyecto", "Empleado", 3, 40],
            ["P.003", "Unknown", "Proyecto", "Empleado", 5, 80],
        ]
    )
    result = load(data)
    assert "Former" not in {r["recurso"] for r in result["filas"]}
    unknown = next(r for r in result["filas"] if r["recurso"] == "Unknown")
    assert unknown["horasDiarias"] == 5
    assert unknown["horasEstimadas"] == 80
    assert unknown["banda"] == "NA"
    assert result["workforce"]["partial"]


def test_confirmed_alias_suppresses_duplicate_unassigned_row(source):
    employee(source, name="Ana Ruiz")
    person = Person.objects.create(
        key="ana ruiz", name="Ana Ruiz", clockify_user_id="u1"
    )
    PersonAlias.objects.create(key="ana clockify", person=person)
    result = load(sheets("Ana Clockify"))
    assert len(result["filas"]) == 2
    assert all(r["banda"] == "C1,5" for r in result["filas"])
    assert len(result["personas"]) == 1


def test_missing_source_is_error_without_old_roster_fallback(source):
    source.delete()
    result = load()
    assert not result["ok"]
    assert "Planilla Máster" in result["error"]


def test_overlapping_employment_does_not_choose_a_band(source):
    p = employee(source)
    EmploymentPeriod.objects.create(
        person=p,
        source_sheet="No vigente",
        source_row=4,
        start=date(2026, 12, 1),
        end=date(2026, 12, 20),
        band="OTHER",
    )
    result = load()
    assert result["ok"]
    assert result["personas"] == []
    assert {r["banda"] for r in result["filas"]} == {"NA"}
    assert {r["horasEstimadas"] for r in result["filas"]} == {20, 64}
    assert (
        result["workforce"]["pending"][0]["reason"] == "Vigencias superpuestas"
    )


def test_concurrent_hr_change_rejects_combined_result(source, monkeypatch):
    from apps.capacidad.services import orchestrator

    employee(source)
    original = orchestrator.build_capacity_base

    def build(*args):
        result = original(*args)
        source.revision += 1
        source.save(update_fields=["revision"])
        return result

    monkeypatch.setattr(orchestrator, "build_capacity_base", build)
    result = load()
    assert not result["ok"]
    assert "cambió" in result["error"]


def test_historical_month_stays_on_original_source(source):
    employee(source)
    result = load(month="2026-11")
    assert result["ok"]
    assert "workforce" not in result
    assert result["personas"][0]["banda"] == "OLD"


def test_hr_revision_invalidates_loader_cache(source, monkeypatch):
    employee(source)
    calls = []

    def calculate(month):
        calls.append(month)
        return {"ok": True, "filas": []}

    monkeypatch.setattr(
        "apps.portal.services.capacity_loader.get_capacity_base", calculate
    )
    cache.clear()
    load_capacity("2026-12")
    load_capacity("2026-12")
    source.revision += 1
    source.save(update_fields=["revision"])
    load_capacity("2026-12")
    assert len(calls) == 2
    cache.clear()

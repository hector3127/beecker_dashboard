"""Proyectos de Azure abren sin duplicar su ficha en Sheets."""

from datetime import date, datetime
from unittest.mock import Mock

import pytest
from django.utils import timezone

from apps.clockify.exceptions import ClockifyProjectError
from apps.datastore.models import (
    EvaAzureSource,
    EvaExtraction,
    EvaScopeSnapshot,
)
from apps.ejecutivo.rpc import LazyProjectEntries
from apps.ejecutivo.services.project_orchestrator import (
    load_executive_dashboard,
)
from apps.ejecutivo.services.summary_project import summary_project_row
from tests.fakes import InMemorySheetRepository

pytestmark = pytest.mark.django_db


@pytest.fixture
def block(settings):
    settings.AZURE_STORE_ENABLED = True
    run = EvaExtraction.objects.create(
        cut=date(2026, 11, 24),
        started_at=timezone.now(),
        published=True,
        metrics={"kind": "summary_inventory"},
    )
    source = EvaAzureSource.objects.create(
        extraction=run,
        azure_id="azure",
        name="SBM.P.012",
        payload={},
    )
    return EvaScopeSnapshot.objects.create(
        source=source,
        project_id="SBM.P.012_S1",
        scope="S1",
        row={
            "fields": {
                "project_name": "Compensaciones",
                "client": "Arca",
                "service": "IXB",
                "delivery_manager": "Brandon",
            },
            "budget": "491",
            "iteration_start": "2026-08-13",
            "iteration_finish": "2026-12-07",
            "business_status": "Deployment",
        },
    )


def test_summary_only_project_opens_without_any_project_sheet(block):
    result = load_executive_dashboard(
        InMemorySheetRepository({}),
        block.project_id,
        (lambda _: [], lambda: ()),
        datetime(2026, 11, 24),
    )
    assert not result.get("errorServidor")
    assert result["proyecto"]["nombre"] == "Compensaciones"
    assert result["proyecto"]["cliente"] == "Arca"
    assert result["proyecto"]["deliveryManager"] == "Brandon"
    assert result["proyecto"]["fechaInicio"].startswith("2026-08-13")
    assert summary_project_row("SBM.P.012_S2") is None
    assert summary_project_row("SBM.P.012") is None


def test_summary_dates_take_priority_over_loader_default_range(block):
    entries = LazyProjectEntries(InMemorySheetRepository({}))
    loader = Mock()
    loader.load_project.return_value = []
    entries._loader = loader
    assert entries.full(block.project_id) == []
    assert loader.load_project.call_args.args == (
        block.project_id,
        (date(2026, 8, 13), date(2026, 12, 7)),
    )
    assert loader.load_project.call_args.kwargs == {"authoritative_range": True}
    assert loader.load_project.call_count == 1


def test_project_burn_and_resource_hours_exclude_other_sprints(block):
    from core.time_entries.models import TimeEntry

    def entry(key, task, hours, billable=True):
        return TimeEntry(
            entry_id=key,
            project_id=block.project_id,
            resource_name="Persona",
            entry_date=datetime(2026, 11, 24),
            duration_hours=hours,
            is_billable=billable,
            costing_rate=10,
            task_name=task,
        )

    records = [
        entry("own", "Development_S1", 8),
        entry("other", "Development_S2", 49),
        entry("nonbillable", "Development_S1", 2, False),
        entry("untagged", "", 1),
    ]
    result = load_executive_dashboard(
        InMemorySheetRepository({}),
        block.project_id,
        (lambda _: records, lambda: records),
        datetime(2026, 11, 24),
    )
    assert not result.get("errorServidor")
    assert result["presupuesto"]["burn"] == 9
    assert result["totalesRecursos"]["horasReales"] == 9
    assert result["totalesRecursos"]["horasNoFact"] == 2
    assert result["presupuesto"]["etc"] == 482
    assert result["filasRecursosCompleto"][0]["asignacionPendiente"]
    assert result["totalesRecursos"]["asignacionPendiente"]


def test_summary_hours_stop_at_requested_cut(block, monkeypatch):
    monkeypatch.setattr(
        "apps.portal.services.capacity_cutoff.source_date",
        lambda: date(2026, 12, 1),
    )
    entries = LazyProjectEntries(InMemorySheetRepository({}))
    entries._loader = Mock()
    entries._loader.load_project.return_value = []
    assert entries.full(block.project_id) == []
    entries._loader.load_project.assert_called_once_with(
        block.project_id,
        (date(2026, 8, 13), date(2026, 12, 1)),
        authoritative_range=True,
    )


def test_azure_roles_match_unique_people_and_preserve_manual_roles(block):
    from apps.ejecutivo.services.project_resource_roles import (
        enrich_resource_roles,
    )

    block.row["metadata"] = {
        "desarrolladores": "Daniel León y Ana Pérez",
        "arquitecto": "Dante Galicia",
        "tester": "Luis García",
    }
    block.save()
    rows = [
        {"nombre": "Daniel Leon Pineda", "posicion": ""},
        {"nombre": "Ana Pérez", "posicion": "Business Analyst"},
        {"nombre": "Dante Emanuel Galicia Martinez", "posicion": ""},
        {"nombre": "Luis Garcia Diaz", "posicion": ""},
        {"nombre": "Luis Garcia Perez", "posicion": ""},
    ]
    enrich_resource_roles(block.project_id, rows)
    assert rows[0]["posicion"] == "Developer"
    assert rows[0]["rolFuente"] == "Azure Summary"
    assert rows[1]["posicion"] == "Business Analyst"
    assert rows[2]["posicion"] == "Arquitecto"
    assert rows[3]["posicion"] == rows[4]["posicion"] == ""
    other = [{"nombre": "Daniel Leon Pineda", "posicion": ""}]
    enrich_resource_roles("SBM.P.012_S2", other)
    assert other[0]["posicion"] == ""


def test_missing_summary_dates_remain_an_error_not_zero_hours(block):
    block.row["iteration_start"] = ""
    block.save()
    entries = LazyProjectEntries(InMemorySheetRepository({}))
    entries._loader = Mock()
    entries._loader.load_project.side_effect = ClockifyProjectError("Sin rango")
    with pytest.raises(ClockifyProjectError):
        entries.full(block.project_id)


def test_ambiguous_block_is_not_selected(block):
    EvaScopeSnapshot.objects.create(
        source=block.source,
        project_id=block.project_id,
        scope="S1#2",
        row=block.row,
    )
    assert summary_project_row(block.project_id) is None


def test_closure_uses_published_epic_evidence_for_exact_block(block):
    from apps.ejecutivo.services.summary_project import summary_project_closure

    block.row["eva_metrics"] = {
        "closure_confirmed": True,
        "closed": False,
        "azure_pending": False,
        "status": "Development",
    }
    block.save(update_fields=["row"])
    result = summary_project_closure(block.project_id)
    assert result["available"] and not result["closed"]
    assert result["status"] == "Development"
    assert summary_project_closure("SBM.P.012_S2") is None
    block.row["eva_metrics"]["closed"] = True
    block.save(update_fields=["row"])
    assert summary_project_closure(block.project_id)["closed"]


@pytest.mark.parametrize("unknown", [False, True])
def test_quality_reuses_eva_stage_alerts_and_published_cut(block, unknown):
    from apps.ejecutivo.services.summary_project import summary_project_closure

    block.row.update(
        eva_metrics={
            "azure_pending": unknown,
            "wi": {
                "discovery": {"total": 8, "cerrados": 6, "pendientes": 2},
                "development": {"total": 9, "cerrados": 5, "pendientes": 4},
                "deployment": {"total": 7, "cerrados": 1, "pendientes": 6},
            },
        },
        stages=[
            {"stage": "Discovery", "finish": "2026-11-23"},
            {"stage": "Discovery", "finish": "2026-11-30"},
            {"stage": "Development", "finish": "2026-11-24"},
            {"stage": "Deployment", "finish": "2026-11-25"},
        ],
    )
    block.save(update_fields=["row"])
    result = summary_project_closure(block.project_id)["quality"]
    assert result["available"] is not unknown
    assert result["cut"] == "2026-11-24"
    if not unknown:
        assert result["pending"] == 2
        assert [s["overduePending"] for s in result["stages"]] == [2, 0, 0]
    else:
        assert "pending" not in result


def test_quality_missing_stage_dates_stays_pending(block):
    from apps.ejecutivo.services.summary_project import published_quality

    assert not published_quality(
        {"eva_metrics": {"azure_pending": False, "wi": {}}}, "2026-11-24"
    )["available"]


@pytest.mark.parametrize(
    ("business_status", "status", "pending", "confirmed", "expected"),
    [
        ("Development", "Development", False, True, "Development"),
        ("Discovery", "Deployment", False, False, "Deployment"),
        ("Development", "Development", True, True, None),
        ("Development", "Completed", False, True, None),
        ("Suspendido", "Development", False, True, "Suspendido"),
    ],
)
def test_published_stage_matches_eva_priority(
    block, business_status, status, pending, confirmed, expected
):
    from apps.ejecutivo.services.summary_project import summary_project_closure

    block.row.update(
        business_status=business_status,
        eva_metrics={
            "status": status,
            "azure_pending": pending,
            "closure_confirmed": confirmed,
        },
    )
    block.save(update_fields=["row"])
    assert summary_project_closure(block.project_id)["stage"] == expected


def test_azure_only_project_has_progress_and_overrides_stale_sheet(
    block, monkeypatch
):
    block.project_id = "AMK.012_S4"
    block.scope = "S4"
    block.row.update(
        {
            "fields": {
                "project_name": "Paralelización de solicitudes",
                "client": "Aramark",
                "service": "RaaS",
                "delivery_manager": "DM vigente",
            },
            "budget": 77,
            "iteration_start": "2026-11-09",
            "iteration_finish": "2026-12-03",
            "business_status": "Development",
            "eva_metrics": {
                "azure_pending": False,
                "closed": False,
                "closure_confirmed": True,
                "status": "Development",
                "wi": {
                    "general": {"cerrados": 37, "total": 111},
                    "discovery": {"cerrados": 26, "total": 26},
                    "development": {"cerrados": 9, "total": 39},
                    "deployment": {"cerrados": 0, "total": 29},
                },
            },
        }
    )
    block.save()
    schedule = {
        "available": True,
        "start": "2026-11-09",
        "finish": "2026-12-03",
        "current_stage": "Development",
        "stages": [
            {
                "name": "Discovery",
                "start": "2026-11-09",
                "finish": "2026-11-13",
            },
            {
                "name": "Development",
                "start": "2026-11-16",
                "finish": "2026-11-26",
            },
            {
                "name": "Deployment",
                "start": "2026-11-27",
                "finish": "2026-12-03",
            },
        ],
    }
    monkeypatch.setattr(
        "apps.ejecutivo.services.project_orchestrator.load_current_schedule",
        lambda *args: schedule,
    )
    reader = InMemorySheetRepository(
        {
            "Proyectos": [
                [
                    "ID_Proyecto",
                    "Servicio",
                    "Nombre",
                    "Estado",
                    "Budget_Hrs",
                    "Delivery Manager",
                ],
                [
                    block.project_id,
                    "RaaS",
                    "Nombre viejo",
                    "Completed",
                    1,
                    "DM viejo",
                ],
            ]
        }
    )
    result = load_executive_dashboard(
        reader,
        block.project_id,
        (lambda _: [], lambda: ()),
        datetime(2026, 11, 25, 12),
        object(),
    )
    assert result["proyecto"]["nombre"] == "Paralelización de solicitudes"
    assert result["proyecto"]["deliveryManager"] == "DM vigente"
    assert not result["proyecto"].get("datosFaltantes")
    assert result["presupuesto"]["budget"] == 77
    assert result["avance"]["pct"] == 33.3
    assert result["avance"]["indiceRitmo"] > 0
    assert result["avance"]["fuente"] == "Azure Iterations y work items"
    assert [p["estado"] for p in result["hitos"]] == [
        "Completado",
        "En curso",
        "Pendiente",
    ]
    assert not result["kpisExtra"]["costosDisponibles"]
    assert not result.get("cerrado")

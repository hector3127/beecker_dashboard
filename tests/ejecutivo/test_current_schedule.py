"""Fechas vigentes de iteraciones, sin cruces entre bloques."""

from datetime import datetime
from types import SimpleNamespace

import pytest

from apps.ejecutivo.services.current_schedule import load_current_schedule
from apps.ejecutivo.services.project_orchestrator import (
    load_executive_dashboard,
)
from tests.ejecutivo.test_project_parity import (
    build_reader,
    load_portfolio_entries,
    load_project_entries,
)

NOW = datetime(2026, 11, 25, 12)


def gateway(monkeypatch, iterations):
    monkeypatch.setattr(
        "apps.ejecutivo.services.current_schedule.list_azure_projects",
        lambda azure: ["AMK.004"],
    )
    monkeypatch.setattr(
        "apps.ejecutivo.services.current_schedule.resolve_azure_project",
        lambda *args: "AMK.004",
    )
    return SimpleNamespace(list_iterations=lambda name: iterations)


def iteration(block, stage, start, finish):
    return {
        "path": f"AMK.004\\General_{block}\\{stage}_{block}",
        "fechaInicio": start,
        "fechaFin": finish,
    }


def test_exact_block_calendar_does_not_shift_utc_dates(monkeypatch):
    azure = gateway(
        monkeypatch,
        [
            iteration("S1", "Deployment", "2024-10-01", "2024-11-12"),
            iteration("CR", "Discovery", "2026-05-07T00:00:00Z", "2026-06-16"),
            iteration("CR", "Deployment", "2026-09-11", "2026-11-27T00:00:00Z"),
        ],
    )
    result = load_current_schedule(azure, "AMK.004_CR", NOW)
    assert result["start"] == "2026-05-07"
    assert result["finish"] == "2026-11-27"
    assert result["current_stage"] == "Deployment"
    assert len(result["stages"]) == 2
    missing = load_current_schedule(azure, "AMK.004_S2", NOW)
    assert not missing["available"]
    assert missing["finish"] == ""
    assert missing["stages"] == []
    assert "closed" not in result


@pytest.mark.parametrize("available", [True, False])
def test_executive_uses_current_dates_without_replacing_history(
    monkeypatch,
    available,
):
    schedule = {
        "source": "Azure Iterations",
        "available": available,
        "start": "2026-09-01" if available else "",
        "finish": "2026-12-31" if available else "",
        "current_stage": "Development" if available else "",
    }
    monkeypatch.setattr(
        "apps.ejecutivo.services.project_orchestrator.load_current_schedule",
        lambda *args: schedule,
    )
    monkeypatch.setattr(
        "apps.ejecutivo.services.project_orchestrator.load_stage_work_items",
        lambda *args: {},
    )
    result = load_executive_dashboard(
        build_reader({}),
        "RAS.001_S2",
        (load_project_entries, load_portfolio_entries),
        NOW,
        object(),
    )
    project = result["proyecto"]
    assert project["calendarioActual"] == schedule
    assert project["nivelRiesgoFecha"] == ("Bajo" if available else "Sin dato")
    if available:
        assert project["fechaFinEstimada"].startswith("2026-12-31")
        assert result["avance"]["pctTiempoTranscurrido"] < 100
    else:
        assert not project["fechaFinEstimada"]
        assert result["avance"]["pctTiempoTranscurrido"] is None
    assert result["hitosHistoricos"]
    assert result["hitos"] == []
    assert result["avance"]["desglose"]["workItemsTotal"] == 0
    assert result["avance"]["desglose"]["pctWorkItems"] is None

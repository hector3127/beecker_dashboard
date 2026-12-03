"""Cambios solicitados en la revisión de Operativa del 23/11."""

from datetime import date
from types import SimpleNamespace

import pytest

from apps.portal.services.operations_live import (
    eva_insights,
    person_capacity,
    team_at_report_day,
)


def test_eva_quality_sums_only_red_pending_stages_and_keeps_missing_unknown():
    project = SimpleNamespace(
        project_id="IXB.A",
        service="IXB",
        deviation_days=12,
        azure_pending=False,
        stages=[
            SimpleNamespace(pending=3, alert=True),
            SimpleNamespace(pending=9, alert=False),
        ],
    )
    result = eva_insights([project])
    assert result["open_items"] == 3
    assert result["delay_services"] == [{"service": "IXB", "days": 12}]
    project.azure_pending = True
    assert eva_insights([project])["open_items"] is None


def test_capacity_at_cut_respects_midmonth_start_without_mutating_source(
    settings,
):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-20T23:00:00-06:00"
    person = {
        "nombre": "Ulises",
        "capacidadHoras": 80,
        "capacidadInicio": "2026-11-16",
        "total": 40,
    }
    assert person_capacity(person, "2026-11") == 32
    team = {
        "mes": "2026-11",
        "jornada": 8,
        "personas": [person],
        "resumen": {"registradas": 40, "base": 80},
    }
    result = team_at_report_day(team)
    assert result["resumen"]["base"] == 32
    assert result["resumen"]["saldo"] == -8
    assert result["resumen"]["utilizacion"] == 125
    assert person["capacidadHoras"] == 80


def test_resource_period_requests_only_selected_months(monkeypatch, rf):
    from apps.portal import views
    from apps.portal.services.facturability_loader import MonthSources
    from apps.portal.services.period_filter import parse_period

    called = []

    def load(month):
        called.append(month)
        return MonthSources(month, {"areas": [], "detalle": []})

    monkeypatch.setattr(views, "load_month_sources", load)
    request = rf.get("/operativa/facturabilidad/recurso/", {"mes": "2026-11"})
    period = parse_period({"mes": "2026-11"}, date(2026, 11, 23))
    views.recurso_data(request, period)
    assert called == ["2026-11"]
    called.clear()
    request = rf.get(
        "/operativa/facturabilidad/recurso/", {"mes": "2026-11", "ventana": "3"}
    )
    views.recurso_data(request, period)
    assert called == ["2026-09", "2026-10", "2026-11"]


def test_departed_resource_has_blank_current_percent_and_no_average():
    from apps.portal.services.facturability import build_resources
    from tests.portal.test_views import facturable_gse

    before = facturable_gse(("Ana", "DEV", "AER", 80))
    after = {
        **facturable_gse(("Ana", "DEV", "AER", 0)),
        "plantillaBajas": ["Ana"],
    }
    row = build_resources([("2026-10", before), ("2026-11", after)])[0]
    assert row.percents[0] is not None
    assert row.percents[1] is None
    assert row.average is None


@pytest.mark.django_db
def test_live_gse_preserves_other_areas_and_uses_installed_billable(
    monkeypatch,
):
    from django.utils import timezone

    from apps.datastore.models import ClockifyMonthSync, SyncRun
    from apps.portal.services.operations_live import live_gse

    ClockifyMonthSync.objects.create(
        month=date(2026, 11, 1),
        synced_at=timezone.now(),
        entries_count=0,
        total_seconds=0,
        run=SyncRun.objects.create(kind="clockify", status="ok"),
    )
    team = {
        "personas": [{"nombre": "Ana", "rol": "DEV", "capacidadHoras": 160}],
        "filas": [
            {
                "nombre": "Ana",
                "idProyecto": "ROC.A.001",
                "facturables": 10,
                "noFacturables": 2,
            }
        ],
    }
    monkeypatch.setattr(
        "apps.capacidad.services.team_capacity.build_team_capacity",
        lambda *_: team,
    )
    source = {
        "mes": "2026-11",
        "plantilla": [{"nombre": "ROC", "rol": "ROC", "capacidad_horas": 168}],
        "detalle": [
            {
                "recurso": "ROC",
                "area": "ROC",
                "servicio": "ROC",
                "horas": 3,
                "categorias": ["Facturable"],
            }
        ],
    }
    result = live_gse(source, "2026-11", None)
    assert result["installed_live"]
    assert any(r["recurso"] == "ROC" for r in result["detalle"])
    assert (
        sum(
            r["horas"]
            for r in result["detalle"]
            if r["recurso"] == "Ana" and r["categorias"] == ["Facturable"]
        )
        == 10
    )
    assert live_gse(source, "2026-10", None) is source

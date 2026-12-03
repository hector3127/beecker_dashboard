"""Regression checks for the operational sources used by EVA cards."""

import warnings
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from django.core.cache import cache
from django.core.cache.backends.base import CacheKeyWarning
from django.utils import timezone

from apps.portal.services.eva1 import build_eva1_view
from apps.portal.services.eva2 import build_eva2_view
from apps.portal.services.eva_loader import Eva1Load, Eva2Load, build_eva1_card
from apps.portal.services.operational_sources import (
    eva_projects,
    legacy_capacity,
    manager_monthly_history,
    tagged_investment,
)
from apps.portal.services.portfolio_summary import summarize_portfolio
from core.exceptions import SheetsError
from core.time_entries.models import TimeEntry


def test_investment_cache_accepts_long_ids_and_tracks_project_dates():
    cache.clear()
    project = SimpleNamespace(
        project_id="Proyecto con espacios " * 20,
        start="2026-01-01",
        end="2026-12-31",
    )
    with (
        warnings.catch_warnings(),
        patch(
            "apps.portal.services.operational_sources.build_sheet_repository"
        ),
        patch(
            "apps.portal.services.operational_sources.build_clockify_loader"
        ) as loader,
    ):
        warnings.simplefilter("error", CacheKeyWarning)
        loader.return_value.load_project.return_value = []
        first = tagged_investment([project])
        assert tagged_investment([project]) == first
        assert loader.return_value.load_project.call_count == 1
        project.end = "2026-11-30"
        tagged_investment([project])
        assert loader.return_value.load_project.call_count == 2


def test_manager_cache_accepts_spaces_and_keeps_managers_separate():
    cache.clear()
    with (
        warnings.catch_warnings(),
        patch(
            "apps.portal.services.operational_sources.build_sheet_repository"
        ) as repository,
        patch(
            "apps.portal.services.operational_sources.tagged_investment",
            side_effect=[
                {"complete": True, "monthly": [], "marker": "first"},
                {"complete": True, "monthly": [], "marker": "second"},
            ],
        ) as investment,
    ):
        warnings.simplefilter("error", CacheKeyWarning)
        repository.return_value.read_as_objects.return_value = []
        repository.return_value.read_values.return_value = []
        repository.return_value.sheet_exists.return_value = False
        manager = "Alberto Carlos Rodríguez Veloz"
        first = manager_monthly_history(manager, [])
        assert manager_monthly_history(manager, []) == first
        assert (
            manager_monthly_history("Otro Delivery Manager", [])["marker"]
            == "second"
        )
        assert investment.call_count == 2
        today = timezone.localdate()
        year, month = divmod(today.year * 12 + today.month - 6, 12)
        assert investment.call_args.kwargs["date_range"] == (
            date(year, month + 1, 1),
            today,
        )


def test_graph_limits_downloads_without_changing_full_investment_scope():
    cache.clear()
    project = SimpleNamespace(
        project_id="TEST", start="2025-01-01", end="2026-12-31"
    )
    expired = SimpleNamespace(
        project_id="OLD", start="2025-01-01", end="2025-12-31"
    )
    bounds = (date(2026, 5, 1), date(2026, 10, 14))
    with (
        patch(
            "apps.portal.services.operational_sources.build_sheet_repository"
        ),
        patch(
            "apps.portal.services.operational_sources.build_clockify_loader"
        ) as factory,
    ):
        loader = factory.return_value
        loader.load_project.return_value = []
        tagged_investment([project, expired], date_range=bounds)
        loader.load_project.assert_called_once_with("TEST", bounds)
        tagged_investment([project, expired], date_range=bounds)
        assert loader.load_project.call_count == 1
        tagged_investment([project])
        assert loader.load_project.call_count == 2
        loader.load_project.assert_called_with(
            "TEST", (date(2025, 1, 1), date(2026, 12, 31))
        )
        assert project.start == "2025-01-01"
        assert project.end == "2026-12-31"


def test_eva_renewal_and_health_population():
    aer = Eva1Load(
        build_eva1_view(
            [
                {
                    "idProyecto": "A",
                    "renewalDias": 10,
                    "budget": 100,
                    "burn": 95,
                    "avance": 95,
                }
            ]
        ),
        "",
    )
    ixb = Eva2Load(
        build_eva2_view(
            [
                {
                    "idProyecto": "I",
                    "status": "Deployment",
                    "fechaFin": "2027-12-31",
                    "desviacionDias": 50,
                    "budget": 100,
                    "avance": 50,
                },
                {
                    "idProyecto": "P",
                    "status": "Suspendido",
                    "desviacionDias": -5,
                },
            ]
        ),
        "",
    )
    assert build_eva1_card(aer).time_cost.time_days == 10
    summary = summarize_portfolio(eva_projects(ixb, aer))
    assert summary.in_progress == 2 and summary.paused == 1
    assert summary.health.on_time == 1 and summary.health.at_risk == 1


def test_tagged_hours_are_deduplicated():
    cache.clear()
    entry = TimeEntry(
        "same",
        "IXB.A",
        "Test",
        None,
        3,
        False,
        0,
        tags=("INV_OPERATIVA", "INV_COMERCIAL"),
    )
    projects = build_eva2_view(
        [{"idProyecto": "IXB.A", "status": "Discovery"}]
    ).projects
    with (
        patch(
            "apps.portal.services.operational_sources.build_sheet_repository"
        ),
        patch(
            "apps.portal.services.operational_sources.build_clockify_loader"
        ) as loader,
    ):
        loader.return_value.load_project.return_value = [entry, entry]
        result = tagged_investment(projects)
        assert result["totals"] == {
            "operational": 3,
            "commercial": 3,
        }
        assert len(result["records"]) == 2
        assert {r["category"] for r in result["records"]} == {
            "commercial",
            "operational",
        }
        assert all(
            r["resource"] == "Test" and r["project"] == "IXB.A"
            for r in result["records"]
        )


def test_capacity_card_maps_the_team_summary(monkeypatch):
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.build_sheet_repository",
        lambda: object(),
    )
    cache.clear()
    team = {
        "diasHabiles": 22,
        "filas": [{"idProyecto": "AER.1", "total": 8925.06}],
        "resumen": {
            "personas": 68,
            "conHoras": 52,
            "sobreJornada": 14,
            "base": 11968.0,
            "registradas": 8925.06,
            "facturables": 7800.0,
            "saldo": 3042.94,
        },
    }
    with patch(
        "apps.portal.services.operational_sources.build_team_capacity",
        return_value=team,
    ):
        value = legacy_capacity("2026-10")

    expected = {
        "month": "2026-10",
        "people": 68,
        "registered_people": 52,
        "days": 22,
        "base": 11968.0,
        "consumed": 8925.06,
        "billable": 7800.0,
        "available": 3042.94,
        "over": 14,
        "pending": 0,
    }
    assert {key: value[key] for key in expected} == expected
    assert (
        sum(category["hours"] for category in value["categories"])
        == value["consumed"]
    )
    assert value["through"] is None and value["cutoff"] is None


def test_clockify_mpb_dates_use_full_eva_layout():
    from datetime import date

    from apps.clockify.services.date_ranges import ProjectDateRangeResolver

    class Reader:
        def sheet_exists(self, name):
            return True

        def read_values(self, name):
            headers = [""] * 64
            row = [""] * 64
            for index, value in [
                (1, "CLIENTE"),
                (2, "ID"),
                (5, "SERVICE"),
                (19, "ESTATUS"),
                (40, "INICIO"),
                (41, "FIN"),
            ]:
                headers[index] = value
            for index, value in [
                (2, "AER.AWN.001"),
                (5, "AER"),
                (40, "06/10/2025"),
                (41, "06/10/2026"),
            ]:
                row[index] = value
            return [headers, row]

    result = ProjectDateRangeResolver(Reader(), date(2026, 10, 13)).resolve(
        "AER.AWN.001"
    )
    assert result.start_date == date(2025, 10, 6)
    assert result.end_date == date(2026, 10, 6)


def test_capacity_card_reports_unreadable_sources(monkeypatch):
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.build_sheet_repository",
        lambda: object(),
    )
    cache.clear()
    with patch(
        "apps.portal.services.operational_sources.build_team_capacity",
        side_effect=SheetsError("sin conexion"),
    ):
        value = legacy_capacity("2026-10")

    assert value["error"] and "base" not in value


def test_health_requires_short_time_and_low_remaining_hours():
    from datetime import date
    from types import SimpleNamespace

    from apps.portal.services.operational_sources import remaining_days

    projects = build_eva2_view(
        [
            {
                "idProyecto": "TIME",
                "fechaFin": "2026-10-20",
                "budget": 100,
                "burn": 20,
                "avance": 20,
            },
            {
                "idProyecto": "RISK",
                "fechaFin": "2026-10-20",
                "budget": 100,
                "burn": 95,
                "avance": 95,
            },
            {
                "idProyecto": "HOURS",
                "fechaFin": "2026-12-31",
                "budget": 100,
                "burn": 101,
                "avance": 101,
            },
            {
                "idProyecto": "DATE",
                "fechaFin": "2026-10-12",
                "budget": 100,
                "burn": 20,
                "avance": 20,
            },
            {
                "idProyecto": "LOW",
                "fechaFin": "2026-12-31",
                "budget": 100,
                "burn": 95,
                "avance": 95,
            },
        ]
    )
    with patch(
        "apps.portal.services.operational_sources.timezone.localdate",
        return_value=date(2026, 10, 13),
    ):
        rows = eva_projects(
            SimpleNamespace(view=projects),
            SimpleNamespace(view=SimpleNamespace(projects=[])),
        )
        assert {row.project_id: row.health for row in rows} == {
            "TIME": "A tiempo",
            "RISK": "En Riesgo",
            "HOURS": "Cr\u00edtica",
            "DATE": "Cr\u00edtica",
            "LOW": "A tiempo",
        }
        assert (
            remaining_days(
                next(p for p in projects.projects if p.project_id == "TIME")
            )
            == 7
        )


def test_risks_use_azure_titles_and_dashboard_open_rows():
    from apps.portal.services.operational_sources import aer_open_risks

    cache.clear()
    assert build_eva2_view(
        [{"idProyecto": "I", "riesgos": ["Azure risk"]}]
    ).projects[0].risk_titles == ("Azure risk",)
    with patch(
        "apps.portal.services.operational_sources.build_sheet_repository"
    ) as repository:
        repository.return_value.read_as_objects.return_value = [
            {"ID_Proyecto": "A", "Riesgo": "Open risk", "Estado": "Abierto"},
            {"ID_Proyecto": "A", "Riesgo": "Closed risk", "Estado": "Cerrado"},
            {"ID_Proyecto": "B", "Riesgo": "Other risk", "Estado": "Abierto"},
        ]
        assert aer_open_risks(["A", "Z"]) == {"A": 1, "Z": 0}


def test_both_investment_tags_are_preserved_in_monthly_graph(monkeypatch):
    from datetime import datetime

    cache.clear()
    project = SimpleNamespace(
        project_id="P", name="P", start="2026-01-01", end="2026-10-31"
    )
    entry = TimeEntry(
        "dual",
        "P",
        "Ana",
        datetime(2026, 10, 1),
        3,
        False,
        0,
        tags=(" inv_operativa ", "INV_COMERCIAL"),
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.timezone.localdate",
        lambda: date(2026, 10, 31),
    )
    with (
        patch(
            "apps.portal.services.operational_sources.build_sheet_repository"
        ),
        patch(
            "apps.portal.services.operational_sources.build_clockify_loader"
        ) as factory,
    ):
        factory.return_value.load_project.return_value = [entry, entry]
        result = tagged_investment([project])
    assert result["totals"] == {"operational": 3, "commercial": 3}
    assert result["monthly"][-1]["operational"] == 3
    assert result["monthly"][-1]["commercial"] == 3

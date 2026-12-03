from unittest.mock import patch

from django.core.cache import cache

from apps.portal.services.executive_operations import (
    burn_key,
    operations_summary,
    population,
)


def test_operations_weighted_totals_and_negative_etc():
    cache.clear()
    projects = [
        {"id": "P1", "budget": 100, "start": "2026-01-01", "end": "2026-09-01"},
        {"id": "P2", "budget": 900, "start": "2025-01-01", "end": "2026-09-01"},
    ]
    for project, hours in zip(projects, (150, 900), strict=True):
        cache.set(
            burn_key(project),
            {
                "burn": hours,
                "metric_entries": {
                    project["id"]: {
                        "hours": hours,
                        "month": "2026-08",
                        "billable": True,
                        "operational": project["id"] == "P1",
                        "commercial": False,
                    },
                    "uncovered": {
                        "hours": 20,
                        "month": "2026-09",
                        "billable": True,
                        "operational": False,
                        "commercial": True,
                    },
                },
            },
        )
    with (
        patch(
            "apps.portal.services.executive_operations.population",
            return_value=projects,
        ),
        patch(
            "apps.portal.services.executive_operations.installed_capacity_metrics",
            return_value={
                "facturability_capacity": 800,
                "facturability_consumed_hours": 1050,
                "facturability": 131.25,
                "facturability_pending_months": [],
                "facturability_partial": True,
                "capacity_billable_hours": 750,
                "facturability_period": "Periodo",
                "facturability_cutoff": "2026-11-18",
            },
        ),
    ):
        result = operations_summary()
        assert (
            result["budget"] == 1000
            and result["advance"] == 131.25
            and result["etc"] == -250
        )
        assert not result["partial"]
        assert result["capacity_base"] == 800
        assert result["capacity_consumed_hours"] == 1050
        assert result["capacity_partial"] is True
        assert result["investment_operational"] == 150
        # La misma entrada compartida por dos bloques solo cuenta una vez.
        assert result["investment_commercial"] == 20
        assert (
            result["facturability_capacity"] == result["capacity_base"] == 800
        )
        assert result["facturability_billable_hours"] == 750
        assert result["facturability"] == 93.75
        cache.delete(burn_key(projects[1]))
        result = operations_summary()
        assert (
            result["advance"] == 131.25
            and result["etc"] == -250
            and result["partial"]
        )
        assert result["pending_ids"] == ["P2"]
        assert result["investment_commercial"] == 20
        assert result["investment_operational"] == 150
        assert result["investment_partial"] is True


def test_population_excludes_azure_scopes_outside_period(monkeypatch):
    cache.clear()
    from tests.fakes import InMemorySheetRepository
    from tests.portal.test_kpi_sources import MPB

    monkeypatch.setattr(
        "apps.portal.services.executive_population.azure_scopes",
        lambda: [
            {
                "project_id": pid,
                "fields": {"service": "IxB"},
                "iteration_start": start,
                "iteration_finish": finish,
                "budget": "100",
            }
            for pid, start, finish in (
                ("P1", "2025-12-01", "2026-01-31"),
                ("OLD", "2025-01-01", "2025-12-31"),
                ("FUTURE", "2027-01-01", "2027-12-31"),
            )
        ],
    )
    reader = InMemorySheetRepository({"MPB": [MPB]})
    projects = population(reader)
    assert len(projects) == 1 and projects[0]["id"] == "P1"
    assert projects[0]["budget"] == 100
    assert projects[0]["start"] == "2025-12-01"


def test_missing_capacity_keeps_cut_partial(monkeypatch):
    from apps.portal.services import executive_operations as service

    cache.clear()
    monkeypatch.setattr(service, "population", lambda: [])
    monkeypatch.setattr(
        service,
        "installed_capacity_metrics",
        lambda: {
            "facturability_capacity": 100,
            "facturability_consumed_hours": 50,
            "capacity_billable_hours": 40,
            "facturability": 50,
            "facturability_pending_months": ["2026-11"],
            "facturability_partial": True,
            "facturability_period": "Periodo",
            "facturability_cutoff": "2026-11-18",
        },
    )
    result = service.operations_summary()
    assert result["partial"] is True
    assert result["facturability"] is None
    assert result["capacity_base"] is None
    assert result["capacity_pending_months"] == ["2026-11"]
    cache.clear()

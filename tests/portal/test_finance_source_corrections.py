"""Confirmed Finance exceptions preserve revenue, costs and ID boundaries."""

import pytest
from django.core.cache import cache

from apps.portal.services import revenue_costs
from apps.portal.services.financial_service_classification import (
    operational_service,
)
from apps.portal.services.opportunity_cost_scope import month_owners
from apps.portal.services.opportunity_profitability import (
    build_opportunities,
    excluded_service,
)
from tests.portal.test_opportunity_profitability import reader


def test_nemak_exception_keeps_confirmed_revenue_and_commercial_margin():
    cache.clear()
    source = reader(
        [
            "Confirmed",
            "Nemak",
            "NEM-MX-AER-009",
            "Specialized Service",
            "AER.NEM.003",
            168,
            "2026-04-30",
            4751,
            0.5866,
        ]
    )
    cache.set(
        revenue_costs.key("AER.NEM.003"),
        {"cost": 1000, "complete": True, "entries": {"nemak": 1000}},
    )
    result = build_opportunities(source)
    account = result["accounts"][0]
    opportunity = result["opportunities"][0]
    assert account["period_revenue"] == 4751
    assert account["cost"] == 1000
    assert opportunity["services"] == ["RPA Cells"]
    assert opportunity["sold_margin"] == 58.66
    assert month_owners(source.sheets["DataRevenue"])
    assert source.sheets["DataRevenue"][1][3] == "Specialized Service"


@pytest.mark.parametrize(
    "pid", ["GPO.006", "GPO.006_CR", "GPO.006_S2", "GPO.006_Bolsa de horas"]
)
def test_posadas_saas_excludes_revenue_and_inventory_cost(monkeypatch, pid):
    cache.clear()
    source = reader(
        [
            "Collected",
            "Posadas",
            "BOT",
            "RPA Bots",
            "GPO.007",
            0,
            "2026-04-30",
            1000,
            0.6,
        ],
        [
            "Collected",
            "Posadas",
            "SaaS",
            "RPA Bots",
            pid,
            0,
            "2026-04-30",
            900,
            0.6,
        ],
    )
    source.sheets["MPB"] = []
    monkeypatch.setattr(
        "apps.portal.services.cost_project_inventory.inventory",
        lambda _: {
            pid: {"id": pid, "accounts": {"Posadas"}, "services": {"RPA Bots"}}
        },
    )
    cache.set(
        revenue_costs.key("GPO.007"),
        {"cost": 100, "complete": True, "entries": {"bot": 100}},
    )
    cache.set(
        revenue_costs.key(pid),
        {"cost": 800, "complete": True, "entries": {"saas": 800}},
    )
    account = build_opportunities(source)["accounts"][0]
    assert account["period_revenue"] == 1000
    assert account["cost"] == 100


def test_posadas_without_revenue_cannot_reenter_from_inventory(monkeypatch):
    cache.clear()
    source = reader(
        [
            "Collected",
            "Posadas",
            "BOT",
            "RPA Bots",
            "GPO.007",
            0,
            "2026-04-30",
            1000,
            0.6,
        ]
    )
    source.sheets["MPB"] = []
    monkeypatch.setattr(
        "apps.portal.services.cost_project_inventory.inventory",
        lambda _: {
            "gpo.006": {
                "id": "GPO.006",
                "accounts": {"Posadas"},
                "services": {"RaaS"},
            }
        },
    )
    cache.set(
        revenue_costs.key("GPO.007"),
        {"cost": 100, "complete": True, "entries": {"bot": 100}},
    )
    cache.set(
        revenue_costs.key("GPO.006"),
        {"cost": 800, "complete": True, "entries": {"saas": 800}},
    )
    assert build_opportunities(source)["accounts"][0]["cost"] == 100


def test_exceptions_do_not_include_other_specialized_services_or_similar_ids():
    assert excluded_service(
        "Specialized Service", "AER.NEM.004", "NEM-MX-AER-009"
    )
    assert excluded_service("Specialized Service", "AER.NEM.003", "OTHER")
    assert operational_service("RPA Bots", "GPO.0060") == "RPA Bots"
    assert operational_service("RaaS", "GPO.0070") == "RaaS"
    assert excluded_service("Other Revenue", "Viáticos")
    assert not excluded_service("Other Revenue", "OTHER")


def test_placeholder_revenue_is_kept_with_pending_cost():
    cache.clear()
    result = build_opportunities(
        reader(
            [
                "Confirmed",
                "Cuenta",
                "Pendiente alta",
                "RaaS",
                "TBD",
                0,
                "2026-04-30",
                1000,
                0.6,
            ]
        )
    )
    account = result["accounts"][0]
    assert account["period_revenue"] == 1000
    assert account["cost"] is None
    assert account["partial"]

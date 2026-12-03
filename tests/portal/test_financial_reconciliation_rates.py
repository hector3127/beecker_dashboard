"""Historical rates and real entry identities in the finance reconciliation."""

from datetime import date, datetime
from unittest.mock import Mock

import pytest
from django.core.cache import cache

from apps.clockify.services.clockify_client import ClockifyProject
from apps.portal.services import revenue_costs
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.monthly_profitability import (
    load_monthly_profitability,
)
from apps.portal.services.opportunity_profitability import build_opportunities
from core.time_entries.models import TimeEntry
from tests.fakes import InMemorySheetRepository


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    cache.clear()
    monkeypatch.setattr(
        revenue_costs.timezone, "localdate", lambda: date(2026, 11, 26)
    )
    monkeypatch.setattr(revenue_costs, "azure_scopes", list)
    monkeypatch.setattr(
        "apps.portal.services.cost_project_inventory.azure_scopes", list
    )
    yield
    cache.clear()


def repository(ids, *, january="B1", march="B2", crossmargin=None):
    sheets = {
        "DataRevenue": [
            [
                "Status",
                "Account",
                "Opportunity",
                "Service",
                "ID",
                "Hours",
                "Date",
                "USD",
                "Margin",
            ],
            *[
                [
                    "Collected",
                    "Cuenta",
                    "Oportunidad",
                    "RaaS",
                    pid,
                    "",
                    "2026-10-01",
                    100,
                    0.5,
                ]
                for pid in ids
            ],
        ],
        "Bandas/rol": [
            [
                "Nombre",
                "ROL",
                "Enero 2026",
                "Febrero 2026",
                "Marzo 2026",
                "Octubre 2026",
                "Diciembre 2026",
            ],
            ["Ana", "Dev", january, "", march, "B3", "B4"],
        ],
        "Master rates": [
            ["Banda", "", "", "Rate"],
            ["B1", "", "", 10],
            ["B2", "", "", 20],
            ["B3", "", "", 30],
            ["B4", "", "", 40],
        ],
    }
    if crossmargin is not None:
        sheets["CrossMargen"] = crossmargin
    return InMemorySheetRepository(sheets)


def calculate(monkeypatch, reader, entries, pid="CLIENT.001"):
    loader = Mock()
    loader.load_project.return_value = entries
    monkeypatch.setattr(
        revenue_costs, "build_clockify_loader", lambda _: loader
    )
    context = revenue_costs.prepare_cost_context(reader=reader, ids=[pid])
    result = revenue_costs.calculate_project_cost(pid, context=context)
    return result, cache.get(revenue_costs.key(pid))


def test_band_is_selected_by_work_month_with_previous_month_fallback(
    monkeypatch,
):
    reader = repository(["CLIENT.001"])
    entries = [
        TimeEntry("jan", "CLIENT.001", "Ana", datetime(2026, 1, 5), 2, True, 0),
        TimeEntry("feb", "CLIENT.001", "Ana", datetime(2026, 2, 5), 3, True, 0),
        TimeEntry("mar", "CLIENT.001", "Ana", datetime(2026, 3, 5), 4, True, 0),
        TimeEntry(
            "oct", "CLIENT.001", "Ana", datetime(2026, 10, 5), 5, False, 0
        ),
    ]
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 10, 31), "rango")
    ):
        result, saved = calculate(monkeypatch, reader, entries)
    assert result["hours"] == 14
    assert result["cost"] == 280  # 2*10 + 3*10 + 4*20 + 5*30
    assert result["complete"]
    assert [
        saved["entry_details"][eid]["rate"]
        for eid in ("jan", "feb", "mar", "oct")
    ] == [10, 10, 20, 30]
    assert saved["entry_details"]["feb"]["band_month"] == "enero 2026"
    assert saved["entry_details"]["jan"]["rate_source"] == "Bandas/rol"
    assert result["people"][0]["bands"] == ["B1", "B2", "B3"]
    assert result["people"][0]["band_month"] == "Varios meses"
    assert result["people"][0]["rate"] == 20


def test_no_future_band_is_used_when_january_has_no_history(monkeypatch):
    reader = repository(["CLIENT.001"], january="")
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 10, 31), "rango")
    ):
        result, saved = calculate(
            monkeypatch,
            reader,
            [
                TimeEntry(
                    "jan", "CLIENT.001", "Ana", datetime(2026, 1, 5), 2, True, 0
                ),
                TimeEntry(
                    "mar", "CLIENT.001", "Ana", datetime(2026, 3, 5), 3, True, 0
                ),
            ],
        )
    assert result["cost"] == 60
    assert result["missing_hours"] == 2
    assert not result["complete"]
    assert saved["entry_details"]["jan"]["rate"] is None


def test_crossmargin_keeps_priority_and_its_confirmed_last_rate_rule(
    monkeypatch,
):
    reader = repository(
        ["CLIENT.001"], crossmargin=[["Nombre", 1, 9], ["Ana", 5, 15]]
    )
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 10, 31), "rango")
    ):
        result, saved = calculate(
            monkeypatch,
            reader,
            [
                TimeEntry(
                    "jan", "CLIENT.001", "Ana", datetime(2026, 1, 5), 2, True, 0
                ),
                TimeEntry(
                    "oct",
                    "CLIENT.001",
                    "Ana",
                    datetime(2026, 10, 5),
                    3,
                    True,
                    0,
                ),
            ],
        )
    assert result["cost"] == 55
    assert saved["entry_details"]["oct"]["rate_source"] == "CrossMargen"
    assert saved["entry_details"]["oct"]["rate"] == 15


@pytest.mark.parametrize(
    "ids",
    [
        ["GPO.008_Bolsa de horas", "GPO.008_Bolsa Horas"],
        ["AER.PIM.020", "PIM.020"],
    ],
)
def test_alias_rows_do_not_double_total_account_or_month_cost(monkeypatch, ids):
    reader = repository(ids)
    monkeypatch.setattr(revenue_costs, "build_sheet_repository", lambda: reader)
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 10, 31), "rango")
    ):
        for pid in ids:
            cache.set(
                revenue_costs.key(pid),
                {
                    "cost": 75,
                    "hours": 5,
                    "complete": True,
                    "entries": {"same-clockify-entry": 75},
                    "entry_months": {"same-clockify-entry": "2026-10"},
                },
            )
        assert revenue_costs.cost_summary(ids=ids)["cost"] == 75
        monthly = load_monthly_profitability(reader=reader, ids=ids)
        assert monthly["months"][-1]["cost"] == 75
        accounts = build_opportunities(reader, include_entries=True)["accounts"]
        assert accounts[0]["cost"] == 75
        assert len(accounts[0]["_entries"]) == 1


@pytest.mark.parametrize(
    "project_name", ["RAS.001", "RAS.001_S3", "RAS.001_SP30"]
)
def test_unmatched_sp_scope_never_inherits_the_parent_cost(
    monkeypatch, project_name
):
    pid = "RAS.001_SP3"
    reader = repository([pid])
    loader = Mock()
    loader.find_clockify_project.return_value = ClockifyProject(
        "parent", project_name
    )
    monkeypatch.setattr(
        revenue_costs, "build_clockify_loader", lambda _: loader
    )
    context = revenue_costs.prepare_cost_context(reader=reader, ids=[pid])
    with pytest.raises(ValueError, match="Vínculo pendiente"):
        revenue_costs.calculate_project_cost(pid, context)
    loader.load_project.assert_not_called()
    assert cache.get(revenue_costs.key(pid)) is None


def test_exact_sp_project_can_keep_its_own_hours(monkeypatch):
    pid = "RAS.001_SP3"
    reader = repository([pid])
    loader = Mock()
    loader.find_clockify_project.return_value = ClockifyProject(
        "exact", pid + " - Entrega"
    )
    loader.load_project.return_value = [
        TimeEntry("own", pid, "Ana", datetime(2026, 10, 5), 2, True, 0)
    ]
    monkeypatch.setattr(
        revenue_costs, "build_clockify_loader", lambda _: loader
    )
    context = revenue_costs.prepare_cost_context(reader=reader, ids=[pid])
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 10, 31), "rango")
    ):
        result = revenue_costs.calculate_project_cost(pid, context)
    assert result["hours"] == 2
    assert result["cost"] == 60


@pytest.mark.parametrize("suffix", ["Bolsa Horas", "Bolsa de horas"])
def test_hour_bag_cannot_inherit_all_parent_project_entries(
    monkeypatch, suffix
):
    pid = "GPO.006_" + suffix
    source = repository([pid])
    loader = Mock()
    loader.find_clockify_project.return_value = ClockifyProject(
        "parent", "GPO.006"
    )
    monkeypatch.setattr(
        revenue_costs, "build_clockify_loader", lambda _: loader
    )
    context = revenue_costs.prepare_cost_context(reader=source, ids=[pid])
    with pytest.raises(ValueError, match="Vínculo pendiente"):
        revenue_costs.calculate_project_cost(pid, context)
    loader.load_project.assert_not_called()


def test_dedicated_hour_bag_preserves_its_own_cost(monkeypatch):
    pid = "GPO.006_Bolsa Horas"
    source = repository([pid])
    loader = Mock()
    loader.find_clockify_project.return_value = ClockifyProject("bag", pid)
    loader.load_project.return_value = [
        TimeEntry("bag-entry", pid, "Ana", datetime(2026, 10, 5), 2, True, 0)
    ]
    monkeypatch.setattr(
        revenue_costs, "build_clockify_loader", lambda _: loader
    )
    context = revenue_costs.prepare_cost_context(reader=source, ids=[pid])
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 10, 31), "rango")
    ):
        assert revenue_costs.calculate_project_cost(pid, context)["cost"] == 60


@pytest.mark.parametrize(
    "service", ["SaaS", "Licenses", "Servicios especializados"]
)
def test_excluded_inventory_cost_does_not_leak_into_operating_margin(
    monkeypatch, service
):
    source = repository(["DEV"])
    source.sheets["MPB"] = []
    monkeypatch.setattr(
        "apps.portal.services.cost_project_inventory.inventory",
        lambda _: {
            "app": {"id": "APP", "accounts": {"Cuenta"}, "services": {service}}
        },
    )
    cache.set(
        revenue_costs.key("DEV"),
        {"cost": 20, "complete": True, "entries": {"dev": 20}},
    )
    cache.set(
        revenue_costs.key("APP"),
        {"cost": 500, "complete": True, "entries": {"app": 500}},
    )
    account = build_opportunities(source)["accounts"][0]
    assert account["cost"] == 20
    assert account["actual_margin"] == 80


def test_cost_without_a_revenue_project_id_is_visible_and_provisional(
    monkeypatch,
):
    source = repository(["DEV"])
    source.sheets["MPB"] = []
    monkeypatch.setattr(
        "apps.portal.services.cost_project_inventory.inventory",
        lambda _: {
            "missing": {
                "id": "AER.NEM.003",
                "accounts": {"Cuenta"},
                "services": {"AER"},
            }
        },
    )
    cache.set(
        revenue_costs.key("DEV"),
        {"cost": 20, "complete": True, "entries": {"dev": 20}},
    )
    cache.set(
        revenue_costs.key("AER.NEM.003"),
        {"cost": 30, "complete": True, "entries": {"nem": 30}},
    )
    account = build_opportunities(source)["accounts"][0]
    assert account["cost"] == 50
    assert account["period_revenue"] == 100
    assert account["revenue_unlinked_projects"] == ["AER.NEM.003"]
    assert account["revenue_partial"] and account["partial"]
    assert account["cost_partial"] is False


def test_declared_excluded_service_prevents_inventory_fallback(monkeypatch):
    source = repository(["DEV"])
    source.sheets["MPB"] = []
    source.sheets["DataRevenue"].append(
        [
            "Collected",
            "Cuenta",
            "APP sale",
            "SaaS",
            "APP",
            0,
            "2026-10-01",
            900,
            0.8,
        ]
    )
    monkeypatch.setattr(
        "apps.portal.services.cost_project_inventory.inventory",
        lambda _: {
            "app": {"id": "APP", "accounts": {"Cuenta"}, "services": {"RaaS"}}
        },
    )
    cache.set(
        revenue_costs.key("DEV"),
        {"cost": 20, "complete": True, "entries": {"dev": 20}},
    )
    cache.set(
        revenue_costs.key("APP"),
        {"cost": 500, "complete": True, "entries": {"app": 500}},
    )
    account = build_opportunities(source)["accounts"][0]
    assert account["cost"] == 20 and account["period_revenue"] == 100


def test_preparation_keeps_costs_when_file_cache_is_culled(monkeypatch):
    source = repository(["CLIENT.001"])
    with revenue_costs.prepared_cost_scope():
        result, saved = calculate(
            monkeypatch,
            source,
            [
                TimeEntry(
                    "own",
                    "CLIENT.001",
                    "Ana",
                    datetime(2026, 10, 5),
                    2,
                    True,
                    0,
                )
            ],
        )
        assert result["cost"] == 60
        cache.clear()
        retained = revenue_costs.cached_project_cost("CLIENT.001")
        assert retained["entries"] == {"own": 60}
        assert retained["entry_details"]["own"]["hours"] == 2
        assert build_opportunities(source)["accounts"][0]["cost"] == 60
    assert revenue_costs.cached_project_cost("CLIENT.001") is None

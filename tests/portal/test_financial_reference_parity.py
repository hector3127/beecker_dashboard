"""Paridad funcional con la referencia, conservando el rango seleccionado."""

from datetime import date, datetime

import pytest
from django.core.cache import cache

from apps.portal.services.executive_period import (
    ExecutivePeriod,
    applied,
    bounds,
    contains,
)
from apps.portal.services.investment_accounts import investment_projects
from apps.portal.services.opportunity_profitability import build_opportunities
from apps.portal.services.revenue_costs import key
from apps.portal.services.roc_allocation import (
    account_scope,
    market_for_task,
    task_map,
)
from tests.fakes import InMemorySheetRepository

pytestmark = pytest.mark.django_db


def test_financial_account_uses_reference_opportunity_margin():
    """Confirmed participa en la misma base del margen que en el RAR."""
    from apps.portal.services.account_profitability import account_profitability
    from tests.portal.test_opportunity_profitability import reader

    cache.clear()
    source = reader(
        ["Collected", "Acme", "OP", "RaaS", "P1", 0, "2026-09-01", 100, 0.5],
        ["Confirmed", "Acme", "OP", "RaaS", "P1", 0, "2026-09-02", 900, 0.5],
    )
    cache.set(
        key("P1"),
        {"complete": True, "hours": 5, "cost": 50, "entries": {"e": 50}},
    )
    account = account_profitability(source)["accounts"][0]
    reference = build_opportunities(source)["accounts"][0]
    assert account["margin"] == reference["actual_margin"] == 95
    assert (
        account["margin_without_investment"]
        == reference["margin_without_investment"]
    )
    assert account["invoiced"] == 100


def sources():
    return InMemorySheetRepository(
        {
            "ROC": [
                ["Client", "Country", "Market", "ROC ID", "BOT ID"],
                ["Nestlé", "", "Venezuela", "ROC.NSC.001", 2511],
                ["Nestlé", "", "Venezuela", "ROC.NSC.001", 2511],
                ["Nestlé", "MEX", "México/Supply Chain", "ROC.NSC.001", 1217],
            ],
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
                [
                    "Collected",
                    "Nestle Venezuela",
                    "NES-VE",
                    "Support Desk",
                    "ROC.NSC.001",
                    0,
                    "2026-09-01",
                    3000,
                    0.5,
                ],
                [
                    "Collected",
                    "Nestle Mexico",
                    "NES-MX",
                    "Support Desk",
                    "ROC.NSC.001",
                    0,
                    "2026-09-01",
                    5000,
                    0.5,
                ],
            ],
        }
    )


def saved_cost():
    def detail(task, market):
        return {
            "task": task,
            "market": market,
            "hours": 2,
            "person": "Ana",
            "band": "B1",
            "rate": 10,
            "band_month": "octubre",
        }

    return {
        "complete": True,
        "cost": 100,
        "hours": 4,
        "entries": {"ve": 20, "mx": 80},
        "entry_months": {"ve": "2026-09", "mx": "2026-09"},
        "entry_details": {
            "ve": detail("2511 - Process", "venezuela"),
            "mx": detail("1217 - Process", "mexico"),
        },
    }


def test_bot_country_mapping_is_exact_and_deduplicated():
    mapping = task_map(sources(), "ROC.NSC.001")
    assert market_for_task("2511 - Process", mapping) == "venezuela"
    assert market_for_task("12511 - Other", mapping) == ""
    assert market_for_task("General", mapping) == ""
    from apps.portal.services.roc_allocation import country

    assert country("Mexico / Brasil") == ""
    assert country("Lab Co Inc") == ""
    assert market_for_task("2511 and 1217", mapping) == ""


def test_roc_cost_is_not_charged_in_full_to_each_country():
    cache.clear()
    reader = sources()
    saved = saved_cost()
    assert (
        account_scope(saved, "ROC.NSC.001", "Nestle Venezuela", reader)["cost"]
        == 20
    )
    cache.set(key("ROC.NSC.001"), saved)
    data = build_opportunities(reader)
    rows = {r["account"]: r for r in data["opportunities"]}
    assert rows["Nestle Venezuela"]["cost"] == 20
    assert rows["Nestle Mexico"]["cost"] == 80
    assert sum(a["cost"] for a in data["accounts"]) == 100


def test_unidentified_entries_stay_pending_instead_of_copying_total():
    saved = saved_cost()
    saved["entries"]["unknown"] = 40
    scoped = account_scope(saved, "ROC.NSC.001", "Nestle Venezuela", sources())
    assert scoped["cost"] == 20
    assert not scoped["complete"]
    assert scoped["allocation_pending_entries"] == 1


def test_zero_ids_require_unique_account_prefix():
    reader = InMemorySheetRepository(
        {
            "DataRevenue": [
                ["Status", "Account", "", "", "ID"],
                ["Collected", "Aramark", "", "", "AMK.004_CR"],
                ["Collected", "Sigma", "", "", "AER.SIG.001"],
            ]
        }
    )
    result = investment_projects(reader, ["AMK.000", "SIG.00", "OTHER.000"])
    assert result["amk.000"]["accounts"] == {"Aramark"}
    assert result["sig.00"]["accounts"] == {"Sigma"}
    assert "other.000" not in result


def test_account_summary_matches_its_total_instead_of_mean():
    from apps.access.scope import AccessScope
    from apps.portal.services.financial_cache import snapshot_key
    from apps.portal.services.margins_screen import load_margins

    cache.clear()
    cache.set(key("ROC.NSC.001"), saved_cost())
    data = build_opportunities(sources())
    cache.set(snapshot_key(), {"opportunities": data})
    result = load_margins("Nestle Venezuela", AccessScope.everything())
    assert result["summary"]["basis"] == "account_total"
    assert result["summary"]["actual"] == result["accounts"][0]["actual_margin"]
    assert (
        result["summary"]["deviation"] == result["accounts"][0]["deviation_pp"]
    )


def test_selected_range_keeps_current_month(monkeypatch):
    """Noviembre sigue disponible por decisión explícita del usuario."""
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 19)
    )
    with applied(
        ExecutivePeriod(date(2026, 11, 1), date(2026, 11, 19), "rango")
    ):
        assert bounds() == (date(2026, 11, 1), date(2026, 11, 19))
        assert contains(datetime(2026, 11, 19))
        assert not contains(datetime(2026, 11, 20))


def test_shared_id_is_split_only_when_months_are_exclusive(monkeypatch, client):
    """El detalle usa los mismos registros exclusivos que cada oportunidad."""
    from apps.portal.services.opportunity_cost_scope import (
        load_opportunity_detail,
    )
    from tests.portal.test_opportunity_profitability import reader

    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 19)
    )
    cache.clear()
    source = reader(
        [
            "Collected",
            "Acme",
            "OP-ENE",
            "RaaS",
            "P1",
            0,
            "2026-01-31",
            100,
            0.5,
        ],
        [
            "Collected",
            "Acme",
            "OP-FEB",
            "RaaS",
            "P1",
            0,
            "2026-02-28",
            100,
            0.5,
        ],
    )
    cache.set(
        key("P1"),
        {
            "id": "P1",
            "complete": True,
            "cost": 100,
            "hours": 10,
            "entry_metadata_version": 2,
            "entries": {"jan": 40, "feb": 60},
            "entry_months": {"jan": "2026-01", "feb": "2026-02"},
            "entry_details": {
                "jan": {"person": "Ana", "hours": 4, "rate": 10},
                "feb": {"person": "Beto", "hours": 6, "rate": 10},
            },
        },
    )
    result = build_opportunities(source)
    opportunities = {r["name"]: r for r in result["opportunities"]}
    assert opportunities["OP-ENE"]["cost"] == 40
    assert opportunities["OP-FEB"]["cost"] == 60
    assert result["accounts"][0]["cost"] == 100
    detail = load_opportunity_detail(source, "P1", "Acme", "OP-ENE")
    assert detail["cost"] == 40 and detail["hours"] == 4
    assert [p["name"] for p in detail["people"]] == ["Ana"]
    assert detail["scope_months"] == ["2026-01"]
    assert load_opportunity_detail(source, "P1", "Other", "OP-ENE") is None
    monkeypatch.setattr(
        "core.sheets.factory.build_sheet_repository", lambda: source
    )
    response = client.get(
        "/api/v1/costs/project/",
        {
            "id": "P1",
            "nombre": "Acme",
            "oportunidad": "OP-ENE",
            "periodo": "rango",
            "desde": "2026-01-01",
            "hasta": "2026-12-31",
        },
    )
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["cost"] == 40 and payload["hours"] == 4
    assert payload["people"][0]["name"] == "Ana"
    assert "entry_details" not in payload and "entries" not in payload


def test_confirmed_aramark_identity_uses_historical_clockify_id():
    from apps.portal.services.financial_identity import cost_identity
    from apps.portal.services.revenue_costs import resolve_cost_scope

    assert (
        resolve_cost_scope("ROC.AMK.004", ["ROC.AMK.004"], date(2026, 11, 19))[
            0
        ]
        == "ROC.AMK.001"
    )
    assert cost_identity("ROC.AMK.004.09") == "roc.amk.001.09"
    assert cost_identity("ROC.AMK.005") == "roc.amk.005"


def test_refresh_uses_the_same_selected_range(client, monkeypatch):
    """La actualización y su estado se consultan dentro del mismo corte."""
    from apps.portal.services.financial_cache import snapshot_key

    selected = ExecutivePeriod(date(2026, 11, 1), date(2026, 11, 19), "rango")
    cache.clear()
    with applied(selected):
        cache.set(snapshot_key(), {"loaded_at": "2026-11-19T12:00:00"})
    seen = []

    def refresh(**kwargs):
        seen.append(bounds())
        return {"state": "queued"}

    monkeypatch.setattr(
        "apps.portal.services.executive_refresh.request_refresh", refresh
    )
    monkeypatch.setattr(
        "apps.portal.services.executive_refresh.refresh_status",
        lambda: {"state": "running"},
    )
    url = (
        "/api/v1/screens/margenes/actualizar/?periodo=rango"
        "&desde=2026-11-01&hasta=2026-11-19"
    )
    response = client.post(url)
    assert response.status_code == 200
    assert response.json()["data"]["has_financial_cut"]
    assert seen == [(selected.start, selected.end)]
    assert client.get(url).json()["data"]["has_financial_cut"]

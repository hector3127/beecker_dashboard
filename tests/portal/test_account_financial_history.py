"""Financial account timeline: ownership, monthly evidence and missing data."""

from contextlib import nullcontext
from copy import deepcopy
from datetime import date

import pytest

from apps.portal.services.account_financial_history import build_history
from tests.fakes import InMemorySheetRepository


def saved(entries, complete=True):
    return {
        "complete": complete,
        "entries": {key: value[0] for key, value in entries.items()},
        "entry_months": {key: "2026-01" for key in entries},
        "entry_details": {
            key: {
                "tags": value[1],
                "date": "2026-01-15",
                "rate": 10,
                "person": "Ana",
            }
            for key, value in entries.items()
        },
    }


def report(rows, catalog, costs):
    return build_history(
        "Cuenta",
        InMemorySheetRepository({"DataRevenue": [[]] + rows}),
        catalog,
        costs,
        {"2026-01"},
        date(2026, 2, 1),
    )


def revenue(pid="P.001", amount=100, day="15/01/2026", owner="Cuenta"):
    return ["Collected", owner, "OP1", "IXB", pid, "", day, amount]


def catalog(*ids):
    return {pid.casefold(): {"id": pid, "accounts": {"Cuenta"}} for pid in ids}


def test_twelve_months_classification_deduplication_and_no_dm():
    costs = {
        "p.001": saved({"a": (40, []), "b": (10, ["INV_COMERCIAL"])}),
        "p.002": saved(
            {
                "a": (40, []),
                "c": (5, ["INV_PRODUCTO"]),
                "d": (5, ["INV_OPERATIVA"]),
            }
        ),
        "p.dm": saved({"dm": (90, [])}),
    }
    original = deepcopy(costs)
    data = report(
        [
            revenue(),
            revenue("P.002", 100),
            revenue("P.DM", 30),
            revenue(owner="Otra"),
        ],
        catalog("P.001", "P.002", "P.DM"),
        costs,
    )
    jan = data["months"][0]
    assert len(data["months"]) == 12
    assert jan["revenue"] == 230
    assert jan["cost"] == 60
    assert jan["operational"] == 40
    assert jan["commercial"] == 10
    assert jan["product"] == jan["investment"] == 5
    assert jan["gross_profit"] == 170
    assert jan["margin"] == 73.91
    assert not jan["partial"]
    assert not data["dm_included"]
    assert "P.DM" in data["excluded_dm_ids"]
    assert costs == original


def test_missing_values_and_explicit_zero_are_different():
    data = report([revenue(amount=0)], catalog("P.001"), {"p.001": saved({})})
    assert data["months"][0]["revenue"] == data["months"][0]["cost"] == 0
    assert data["months"][0]["margin"] is None
    assert data["months"][1]["revenue"] is None
    assert data["months"][1]["cost"] is None
    assert data["months"][1]["partial"]


def test_investment_trace_preserves_prepared_amount_and_missing_tariff():
    cost = saved({"a": (19.99, ["INV_COMERCIAL"])}, complete=False)
    cost["entry_details"]["a"].update(hours=2, band="A1", rate=10)
    cost["entry_details"]["missing"] = {
        "date": "2026-01-15",
        "person": "Luis",
        "hours": 3,
        "tags": ["INV_PRODUCTO"],
        "rate": None,
    }
    data = report([revenue()], catalog("P.001"), {"p.001": cost})
    known, missing = data["investment_trace"]
    assert known["amount"] == 19.99  # Keep saved evidence, not 2 * 10.
    assert known["hours"] == 2
    assert known["entry_ids"] == ["a"]
    assert missing["amount"] is None
    assert missing["hours"] == 3
    assert missing["partial"]
    assert data["months"][0]["cost"] == 19.99


def test_existing_catalog_alias_requires_unique_evidence_and_preserves_input():
    from apps.portal.services.account_financial_catalog import extend_catalog

    initial = {"p.001": {"id": "P.001", "accounts": {"Abreviada", "Otra"}}}
    original = deepcopy(initial)
    projects = [{"internal_id": "P.001", "client__name": "Abreviada"}]
    result = extend_catalog(
        initial, "Cuenta", [[], revenue()], projects, [], {}
    )
    assert result["p.001"]["accounts"] == {"Cuenta", "Otra"}
    ambiguous = extend_catalog(
        initial,
        "Cuenta",
        [[], revenue(), revenue(owner="Otra")],
        projects,
        [],
        {},
    )
    assert ambiguous == initial
    assert initial == original


def test_missing_tariff_keeps_available_cost_and_provisional_margin():
    cost = saved({"a": (20, [])}, complete=False)
    cost["entry_details"]["missing"] = {
        "date": "2026-01-15",
        "person": "Pendiente",
        "rate": None,
    }
    jan = report([revenue()], catalog("P.001"), {"p.001": cost})["months"][0]
    assert jan["cost"] == 20
    assert jan["margin"] == 80
    assert jan["partial"]
    assert any("Tarifa pendiente: Pendiente" in note for note in jan["pending"])


def test_untagged_investment_stays_visible_without_assuming_product_account():
    jan = report(
        [revenue()],
        catalog("P.001", "P.000"),
        {"p.001": saved({}), "p.000": saved({"a": (7, [])})},
    )["months"][0]
    assert jan["cost"] == jan["unclassified"] == 7
    assert jan["partial"]


def test_shared_account_does_not_receive_another_accounts_full_cost():
    projects = catalog("P.001")
    projects["p.001"]["accounts"].add("Otra")
    jan = report([revenue()], projects, {"p.001": saved({"a": (100, [])})})[
        "months"
    ][0]
    assert jan["cost"] is None
    assert jan["margin"] is None
    assert jan["partial"]


def test_disagreeing_duplicate_is_included_once_and_marked_for_review():
    jan = report(
        [revenue()],
        catalog("P.001", "P.002"),
        {
            "p.001": saved({"a": (40, [])}),
            "p.002": saved({"a": (80, [])}),
        },
    )["months"][0]
    assert jan["cost"] == 40
    assert jan["partial"]
    assert any("Registro repetido" in note for note in jan["pending"])


def test_catalog_includes_active_2026_ids_only_with_evidenced_account_alias():
    from apps.clockify.services.clockify_client import ClockifyProject
    from apps.portal.services.account_financial_catalog import extend_catalog

    source = [
        [],
        revenue("GNP.004", owner="Grupo Nacional"),
        revenue("X.001", owner="Otra"),
    ]
    projects = [
        {"internal_id": "GNP.004", "client__name": "GNP"},
        {"internal_id": "TYM.GNP.001", "client__name": "GNP"},
        {"internal_id": "GNP.OLD", "client__name": "GNP"},
        {"internal_id": "X.001", "client__name": "Otra"},
    ]
    activity = [
        ClockifyProject("time1", "TYM.GNP.001"),
        ClockifyProject("time2", "X.001"),
    ]
    result = extend_catalog(
        {}, "Grupo Nacional", source, projects, activity, {}
    )
    assert set(result) == {"tym.gnp.001"}
    source.append(revenue("GNP.004", owner="Otra filial"))
    assert (
        extend_catalog({}, "Grupo Nacional", source, projects, activity, {})
        == {}
    )


def test_2025_and_2027_do_not_enter_2026_and_bad_revenue_is_pending():
    data = report(
        [
            revenue(day="15/01/2025"),
            revenue(day="15/01/2027"),
            revenue(amount="#N/A"),
        ],
        catalog("P.001"),
        {},
    )
    assert data["months"][0]["revenue"] is None
    assert all(row["revenue"] is None for row in data["months"])
    assert any("inválido" in note for note in data["months"][0]["pending"])


@pytest.mark.django_db
def test_api_retains_account_authorization_and_cost_permission(
    client, monkeypatch, enforced
):
    from apps.portal.api import account_financial_history as api

    monkeypatch.setattr(
        api,
        "load_account_financial_history",
        lambda name: {"client": name, "dm_included": False},
    )
    response = client.get(
        "/api/v1/screens/cuenta/historia-financiera/", {"nombre": "Cuenta"}
    )
    assert response.status_code in {401, 403}


@pytest.mark.django_db
def test_api_cannot_read_a_foreign_account(client, monkeypatch, enforced):
    from apps.access.scope import AccessScope
    from apps.portal.api import account_financial_history as api

    calls = []
    monkeypatch.setattr(api, "load_account_financial_history", calls.append)
    enforced(
        "limited",
        caps=frozenset({"view_costs"}),
        scope=AccessScope.limited(accounts=["Cuenta"]),
    )
    response = client.get(
        "/api/v1/screens/cuenta/historia-financiera/", {"nombre": "Otra"}
    )
    assert response.status_code == 404
    assert not calls


@pytest.mark.django_db
def test_api_success_encloses_the_service_report_for_the_account_frontend(
    client, monkeypatch, enforced
):
    from apps.portal.services import account_financial_history as service

    source = InMemorySheetRepository({"DataRevenue": [[], revenue()]})
    monkeypatch.setattr(service, "LocalSheets", lambda: source)
    monkeypatch.setattr(
        service, "project_catalog", lambda reader, year: catalog("P.001")
    )
    monkeypatch.setattr(
        service,
        "account_activity_catalog",
        lambda reader, items, name, **kwargs: items,
    )
    monkeypatch.setattr(service, "prepared_cost_scope", nullcontext)
    monkeypatch.setattr(
        service, "cached_project_cost", lambda pid: saved({"a": (40, [])})
    )
    monkeypatch.setattr(service, "source_date", lambda: date(2026, 12, 18))
    enforced("finance", caps=frozenset({"view_costs"}))
    response = client.get(
        "/api/v1/screens/cuenta/historia-financiera/", {"nombre": "Cuenta"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["meta"] == {"year": 2026, "dm_included": False}
    assert body["data"]["client"] == "Cuenta"
    assert len(body["data"]["months"]) == 12
    january = body["data"]["months"][0]
    assert january["revenue"] == 100
    assert january["cost"] == 40
    assert january["margin"] == 60
    assert body["data"]["projects"][0]["id"] == "P.001"


def test_sold_margin_is_weighted_by_revenue_in_period():
    rows = [
        ["Confirmed", "Cuenta", "", "", "P.001", "", "2026-01-31", "100", 0.5],
        ["Confirmed", "Cuenta", "", "", "P.002", "", "2026-01-31", "300", 0.1],
        ["Confirmed", "Cuenta", "", "", "P.003", "", "2026-01-31", "50", ""],
        ["Confirmed", "Cuenta", "", "", "P.001", "", "2027-01-31", "900", 0.9],
    ]
    data = report(rows, {}, {})
    assert data["sold_margin"] == 20
    assert report(rows[2:3], {}, {})["sold_margin"] is None

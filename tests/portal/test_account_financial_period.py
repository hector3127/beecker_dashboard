"""Account-only dates, exact daily slices and later years are read-only."""

from contextlib import nullcontext
from copy import deepcopy
from datetime import date

import pytest

from apps.portal.services.account_financial_history import build_history
from apps.portal.services.account_financial_period import account_period
from apps.portal.services.executive_period import applied, parse
from tests.fakes import InMemorySheetRepository
from tests.portal.test_account_financial_history import catalog, revenue, saved


@pytest.mark.parametrize(
    "query",
    [
        {"periodo": "anio", "anio": "2025"},
        {"periodo": "rango", "desde": "2025-12-31", "hasta": "2026-02-01"},
        {"desde": "2025-01-01", "hasta": "2025-12-31"},
        {"periodo": "rango", "desde": "2026-03-01", "hasta": "2026-02-01"},
        {"periodo": "rango", "desde": "no-fecha", "hasta": "2026-02-01"},
    ],
)
def test_account_rejects_invalid_and_pre_2026_periods(query):
    with pytest.raises((ValueError, TypeError)):
        account_period(query)


def test_limit_does_not_change_shared_period_parser():
    assert parse({"periodo": "anio", "anio": "2025"}).start == date(2025, 1, 1)
    assert account_period({}).start == date(2026, 1, 1)
    assert account_period({"anio": "2027"}).start == date(2027, 1, 1)


def test_partial_month_uses_entry_dates_and_keeps_prepared_amounts():
    cost = saved({"before": (50, []), "in": (20, []), "after": (30, [])})
    cost["entry_details"]["before"]["date"] = "2026-01-09"
    cost["entry_details"]["in"]["date"] = "2026-01-10"
    cost["entry_details"]["after"]["date"] = "2026-01-21"
    original = deepcopy(cost)
    data = build_history(
        "Cuenta",
        InMemorySheetRepository(
            {
                "DataRevenue": [
                    [],
                    revenue(amount=90, day="09/01/2026"),
                    revenue(amount=100, day="10/01/2026"),
                    revenue(amount=200, day="20/01/2026"),
                    revenue(amount=80, day="21/01/2026"),
                ]
            }
        ),
        catalog("P.001"),
        {"p.001": cost},
        {"2026-01"},
        date(2026, 2, 1),
        start=date(2026, 1, 10),
        end=date(2026, 1, 20),
    )
    assert len(data["months"]) == 1
    month = data["months"][0]
    assert month["revenue"] == 300
    assert month["cost"] == 20
    assert month["gross_profit"] == 280
    assert cost == original


def test_unknown_entry_date_is_pending_for_a_partial_month():
    cost = saved({"unknown": (80, [])})
    cost["entry_details"]["unknown"].pop("date")
    data = build_history(
        "Cuenta",
        InMemorySheetRepository({"DataRevenue": [[]]}),
        catalog("P.001"),
        {"p.001": cost},
        {"2026-01"},
        date(2026, 2, 1),
        start=date(2026, 1, 10),
        end=date(2026, 1, 20),
    )
    assert data["months"][0]["partial"]
    assert any("sin fecha" in text for text in data["months"][0]["pending"])


def test_2027_is_supported_without_turning_missing_cost_into_zero():
    data = build_history(
        "Cuenta",
        InMemorySheetRepository(
            {
                "DataRevenue": [
                    [],
                    revenue(amount=500, day="15/01/2027"),
                    revenue(amount=900, day="15/01/2026"),
                ]
            }
        ),
        catalog("P.001"),
        {},
        set(),
        date(2026, 12, 21),
        start=date(2027, 1, 1),
        end=date(2027, 1, 31),
    )
    assert data["year"] == 2027
    assert data["months"][0]["revenue"] == 500
    assert data["months"][0]["cost"] is None
    assert data["months"][0]["margin"] is None


@pytest.mark.django_db
@pytest.mark.parametrize(
    "path",
    [
        "/cuenta/cuenta/",
        "/api/v1/screens/cuenta/finanzas/",
        "/api/v1/screens/cuenta/historia-financiera/",
    ],
)
def test_page_and_financial_apis_reject_pre_2026_urls(client, path, enforced):
    enforced("finance", caps=frozenset({"view_costs", "view_operations"}))
    response = client.get(
        path, {"nombre": "Cuenta", "periodo": "anio", "anio": "2025"}
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_multi_year_reads_separate_annual_evidence_without_writing(monkeypatch):
    from apps.portal.services import account_financial_history as service
    from apps.portal.services.executive_period import current

    rows = [
        [],
        revenue(amount=100, day="15/12/2026"),
        revenue(amount=200, day="15/01/2027"),
    ]
    monkeypatch.setattr(
        service,
        "LocalSheets",
        lambda: InMemorySheetRepository({"DataRevenue": rows}),
    )
    monkeypatch.setattr(
        service, "project_catalog", lambda reader, year: catalog("P.001")
    )
    monkeypatch.setattr(
        service,
        "account_activity_catalog",
        lambda reader, items, name, **kwargs: items,
    )
    monkeypatch.setattr(service, "prepared_cost_scope", nullcontext)
    monkeypatch.setattr(service, "source_date", lambda: date(2027, 2, 1))
    calls = []

    def costs(pid):
        calls.append((pid, current().start, current().end))
        cost = saved(
            {"entry": (30 if current().start.year == 2026 else 50, [])}
        )
        month = "2026-12" if current().start.year == 2026 else "2027-01"
        cost["entry_months"]["entry"] = month
        cost["entry_details"]["entry"]["date"] = month + "-15"
        return cost

    monkeypatch.setattr(service, "cached_project_cost", costs)
    with applied(
        account_period({"desde": "2026-12-01", "hasta": "2027-01-31"})
    ):
        data = service.load_account_financial_history("Cuenta")
    assert [(m["month"], m["revenue"], m["cost"]) for m in data["months"]] == [
        ("2026-12", 100, 30),
        ("2027-01", 200, 50),
    ]
    assert calls == [
        ("P.001", date(2026, 1, 1), date(2026, 12, 31)),
        ("P.001", date(2027, 1, 1), date(2027, 12, 31)),
    ]
    assert data["year"] is None

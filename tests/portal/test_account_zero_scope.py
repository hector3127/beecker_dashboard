"""Investment .000 is separate from tagged hours on ordinary projects."""

from copy import deepcopy

from tests.portal.test_account_financial_history import (
    catalog,
    report,
    revenue,
    saved,
)


def test_zero_scope_uses_project_ids_not_tags_and_does_not_change_total():
    costs = {
        "p.001": saved({"normal": (40, ["INV_OPERATIVA"])}),
        "p.000": saved({"zero": (10, ["INV_COMERCIAL"])}),
    }
    original = deepcopy(costs)
    data = report([revenue()], catalog("P.001", "P.000"), costs)
    month = data["months"][0]
    assert month["cost"] == 50
    assert month["payroll"] == 40
    assert month["zero_cost"] == month["zero_commercial"] == 10
    assert month["zero_investment"] == 0
    assert not month["zero_partial"]
    assert month["zero_pending"] == []
    assert costs == original


def test_unlinked_zero_scope_is_unknown_while_payroll_is_available():
    data = report(
        [revenue()], catalog("P.001"), {"p.001": saved({"a": (40, [])})}
    )
    month = data["months"][0]
    assert month["payroll"] == 40
    assert month["zero_cost"] is None
    assert month["zero_partial"]
    assert month["zero_pending"]
    assert month["cost"] == 40


def test_revenue_errors_remain_common_even_when_zero_cost_is_excluded():
    data = report(
        [revenue(), revenue("P.000", amount="#REF!")],
        catalog("P.001", "P.000"),
        {
            "p.001": saved({"a": (40, [])}),
            "p.000": saved({"zero": (10, [])}),
        },
    )
    assert data["months"][0]["revenue"] == 100
    assert any(
        "revenue inválido" in text
        for text in data["months"][0]["common_pending"]
    )


def test_missing_tariff_is_partial_and_negative_zero_adjustment_is_preserved():
    zero = saved({"known": (-10, ["INV_OPERATIVA"])}, complete=False)
    zero["entry_details"]["unknown"] = {
        "date": "2026-01-15",
        "rate": None,
        "person": "Ana",
        "tags": [],
    }
    data = report(
        [revenue()],
        catalog("P.001", "P.000"),
        {
            "p.001": saved({"a": (40, [])}),
            "p.000": zero,
        },
    )
    month = data["months"][0]
    assert month["zero_cost"] == -10
    assert month["zero_partial"]
    assert month["payroll"] == 40
    assert month["cost"] == 30
    assert any("Tarifa pendiente" in text for text in month["zero_pending"])

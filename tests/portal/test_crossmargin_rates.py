from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.cache import cache

from apps.portal.services import revenue_costs
from apps.portal.services.crossmargin_rates import (
    crossmargin_rate,
    read_crossmargin_rates,
)
from apps.portal.services.executive_period import ExecutivePeriod, applied
from core.time_entries.models import TimeEntry
from tests.fakes import InMemorySheetRepository


def test_exact_person_month_and_missing_real_rate_uses_band_estimate():
    rates = read_crossmargin_rates(
        [["", 1, 2, 9], ["Ána", 10, 12, 18], ["Sin tarifa", "", "", ""]]
    )
    assert crossmargin_rate(rates, "Ana", date(2026, 1, 10)) == (True, 10)
    assert crossmargin_rate(rates, "Ana", date(2026, 3, 10)) == (False, None)
    assert crossmargin_rate(rates, "Ana", date(2026, 11, 10)) == (False, None)
    assert crossmargin_rate(rates, "Otra", date(2026, 11, 10)) == (False, None)
    assert crossmargin_rate(rates, "Sin tarifa", date(2026, 11, 10)) == (
        False,
        None,
    )
    assert crossmargin_rate(rates, "Ana", date(2025, 11, 10)) == (False, None)


def test_invalid_or_duplicate_rows_do_not_invent_rates():
    rates = read_crossmargin_rates([["", 1, 2, 9], ["Ana", "#REF!", -1, "NaN"]])
    assert crossmargin_rate(rates, "Ana", date(2026, 11, 10)) == (False, None)
    assert crossmargin_rate(rates, "Ana", date(2026, 1, 10)) == (True, None)
    with pytest.raises(ValueError, match="duplicada"):
        read_crossmargin_rates([["", 1], ["Ana", 1], ["Ána", 2]])


def test_project_cost_uses_real_month_then_historical_band_estimate(
    monkeypatch,
):
    cache.clear()
    reader = InMemorySheetRepository({"DataRevenue": [[]]})
    loader = Mock()
    loader.load_project.return_value = [
        TimeEntry("jan", "AMK.008", "Ana", datetime(2026, 1, 5), 2, True, 0),
        TimeEntry("nov", "AMK.008", "Ana", datetime(2026, 11, 5), 3, True, 0),
        TimeEntry("band", "AMK.008", "Otra", datetime(2026, 11, 5), 4, True, 0),
    ]
    monkeypatch.setattr(
        revenue_costs, "build_clockify_loader", lambda _: loader
    )
    context = SimpleNamespace(
        reader=reader,
        ids=["AMK.008"],
        allowed_ids={"amk.008"},
        today=date(2026, 11, 23),
        rates={"A2": 7},
        bands={"ana": ("A2", "Noviembre"), "otra": ("A2", "Noviembre")},
        crossmargin=read_crossmargin_rates([["", 1, 9], ["Ana", 10, 18]]),
        azure_ranges=[],
    )
    with applied(
        ExecutivePeriod(date(2026, 1, 1), date(2026, 11, 23), "rango")
    ):
        result = revenue_costs.calculate_project_cost("AMK.008", context)
        saved = cache.get(revenue_costs.key("AMK.008"))
    assert result["cost"] == 69  # 2*10 + 3*7 + 4*7
    assert saved["entry_details"]["jan"]["rate"] == 10
    assert saved["entry_details"]["nov"]["rate"] == 7
    assert saved["entry_details"]["band"]["rate"] == 7
    assert (
        next(p for p in result["people"] if p["name"] == "Ana")["rate"] == 8.2
    )
    cache.clear()

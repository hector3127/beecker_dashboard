"""Rangos inclusivos, capacidad laboral y consumos diarios sin prorratear."""

from datetime import date
from unittest.mock import Mock

import pytest
from django.core.cache import cache

from apps.capacidad.exceptions import CapacityError
from apps.portal.services import capacity_range as service
from apps.portal.services import executive_operations as operations


@pytest.fixture
def source(monkeypatch):
    cache.clear()
    monkeypatch.setattr(
        service.timezone, "localdate", lambda: date(2026, 11, 18)
    )
    monkeypatch.setattr(service, "build_sheet_repository", lambda: object())
    loader = Mock(
        return_value={
            "resumen": {"base": 176, "registradas": 5, "facturables": 3},
            "jornada": 8,
            "personas": [{"capacidadHoras": 176}],
            "daily_billable": {"2026-10-01": 2, "2026-10-02": 1},
            "daily_registered": {
                "2026-10-01": 2,
                "2026-10-02": 3,
            },
        }
    )
    monkeypatch.setattr(service, "build_team_capacity", loader)
    yield loader
    cache.clear()


@pytest.mark.parametrize(
    ("start", "end", "base", "consumed"),
    [(1, 1, 8, 2), (1, 2, 16, 5), (2, 3, 8, 3), (3, 4, 0, 0), (1, 31, 176, 5)],
)
def test_days_are_inclusive_and_follow_installed_capacity(
    source, start, end, base, consumed
):
    result = service.range_month(
        "2026-10", date(2026, 10, start), date(2026, 10, end), prepare=True
    )
    assert result["base"] == base and result["consumed"] == consumed
    assert result["estimated"] is False
    assert source.call_args.kwargs["range_data"] is True
    assert "include_nonworking_days" not in source.call_args.kwargs


def test_monthly_adjustments_are_preserved_and_estimation_is_visible(source):
    source.return_value["resumen"]["base"] = 88
    source.return_value["personas"][0]["capacidadHoras"] = 88
    result = service.range_month(
        "2026-10", date(2026, 10, 1), date(2026, 10, 2), prepare=True
    )
    assert result == {
        "base": 8,
        "consumed": 5,
        "billable": 3,
        "fixed_billable": 0,
        "estimated": True,
    }
    whole = service.range_month(
        "2026-10", date(2026, 10, 1), date(2026, 10, 31)
    )
    assert whole["base"] == 88 and whole["estimated"] is False
    assert source.call_count == 1


def test_holiday_uses_the_same_exclusions_as_installed_capacity(source):
    source.return_value.update(
        resumen={"base": 160, "registradas": 0, "facturables": 0},
        personas=[{"capacidadHoras": 160}],
        daily_registered={},
        daily_billable={},
    )
    result = service.range_month(
        "2026-11", date(2026, 11, 16), date(2026, 11, 16), prepare=True
    )
    assert result["base"] == 0 and result["consumed"] == 0


def test_future_has_planned_capacity_without_requiring_clockify_sync(source):
    source.return_value.update(
        daily_registered={"2026-12-01": 999},
    )
    result = service.range_month(
        "2026-12", date(2026, 12, 1), date(2026, 12, 31), prepare=True
    )
    assert result["base"] == 176 and result["consumed"] == 0
    assert source.call_args.kwargs["require_sync"] is False


def test_missing_sync_is_pending_and_cache_reads_do_not_load_sources(source):
    assert (
        service.range_month("2026-10", date(2026, 10, 1), date(2026, 10, 2))
        is None
    )
    source.assert_not_called()
    source.side_effect = CapacityError("Mes sin sincronizar")
    assert service.range_month(
        "2026-10", date(2026, 10, 1), date(2026, 10, 2), prepare=True
    )["error"]


def test_executive_accepts_partial_months_and_includes_future_capacity(
    source, monkeypatch
):
    monkeypatch.setattr(
        operations, "bounds", lambda: (date(2026, 10, 1), date(2026, 12, 1))
    )
    result = operations.installed_capacity_metrics(prepare=True)
    assert source.call_count == 3
    assert result["facturability_pending_months"] == []
    assert result["facturability_capacity"] > 352
    assert result["facturability_consumed_hours"] == 5
    assert result["facturability_cutoff"] == "2026-11-18"


def test_facturability_uses_same_billable_hours_and_capacity(
    source, monkeypatch
):
    monkeypatch.setattr(
        operations, "bounds", lambda: (date(2026, 10, 1), date(2026, 10, 31))
    )
    metrics = operations.installed_capacity_metrics(prepare=True)
    result = operations.global_facturability(metrics=metrics)
    assert result["facturability_capacity"] == 176
    assert result["facturability_billable_hours"] == 3
    assert result["facturability"] == round(3 / 176 * 100, 2)
    assert result["facturability_source"] == "installed_capacity_period_v3"
    assert result["facturability_pending_months"] == []


def test_unavailable_month_does_not_publish_a_percentage_from_other_months(
    source, monkeypatch
):
    monkeypatch.setattr(
        operations, "bounds", lambda: (date(2026, 10, 1), date(2026, 11, 1))
    )
    source.side_effect = CapacityError("Sin sincronización")
    result = operations.global_facturability(prepare=True)
    assert result["facturability"] is None
    assert result["facturability_pending_months"] == ["2026-10", "2026-11"]


def test_multiple_months_use_total_hours_over_total_capacity(
    source, monkeypatch
):
    monkeypatch.setattr(
        operations, "bounds", lambda: (date(2026, 1, 1), date(2026, 2, 28))
    )
    values = iter(
        [
            dict(base=100, consumed=60, billable=50, estimated=False),
            dict(base=900, consumed=150, billable=90, estimated=False),
        ]
    )
    monkeypatch.setattr(service, "range_month", lambda *a, **kw: next(values))
    result = operations.global_facturability()
    assert result["facturability_capacity"] == 1000
    assert result["facturability_billable_hours"] == 140
    assert result["facturability"] == 14


def test_monthly_chart_uses_same_percentage_as_executive(source, monkeypatch):
    monkeypatch.setattr(
        operations, "bounds", lambda: (date(2026, 10, 1), date(2026, 10, 31))
    )
    source.return_value["daily_fixed_billable"] = {"2026-10-01": 2}
    month = service.installed_month_facturability("2026-10")
    result = operations.global_facturability()
    assert month.capacity == result["facturability_capacity"]
    assert (
        month.fixed_hours + month.variable_hours
        == result["facturability_billable_hours"]
    )
    assert month.global_percent == result["facturability"]


def test_current_month_facturability_uses_elapsed_business_days(source):
    source.return_value.update(
        resumen={"base": 160, "registradas": 100, "facturables": 80},
        personas=[{"capacidadHoras": 160}],
        daily_registered={"2026-11-18": 100},
        daily_billable={"2026-11-18": 80},
        daily_fixed_billable={"2026-11-18": 40},
    )
    # 18/11: doce días hábiles transcurridos, excluido el festivo del 16.
    result = service.installed_month_facturability("2026-11")
    assert result.capacity == 96
    assert result.fixed_hours + result.variable_hours == 80
    assert result.global_percent == 83.33
    assert result.fixed_percent == 41.67
    assert result.variable_percent == 71.43
    assert "18/11/2026" in result.notice


def test_cutoff_and_midmonth_start_do_not_uniformly_prorate_new_hire(
    source, monkeypatch, settings
):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-20T23:00:00-06:00"
    monkeypatch.setattr(
        service.timezone, "localdate", lambda: date(2026, 11, 23)
    )
    source.return_value.update(
        resumen={"base": 240, "registradas": 108, "facturables": 108},
        personas=[
            {"capacidadHoras": 160},
            {"capacidadHoras": 80, "capacidadInicio": "2026-11-16"},
        ],
        daily_registered={"2026-11-20": 100, "2026-11-23": 8},
        daily_billable={"2026-11-20": 100, "2026-11-23": 8},
    )
    result = service.installed_month_facturability("2026-11")
    assert result.capacity == 144  # 112 del vigente + 32 de Ulises.
    assert result.fixed_hours + result.variable_hours == 100
    assert result.global_percent == 69.44

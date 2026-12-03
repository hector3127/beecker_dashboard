"""Capacidad validada de ROC y consumo mensual de la misma base."""

from datetime import date
from decimal import Decimal

import pytest

from apps.portal.models import RocClockifyEntry, RocMonthlyCapacity
from apps.portal.services.roc_monthly_capacity import monthly_summary
from tests.portal.test_roc_clockify import load

pytestmark = pytest.mark.django_db


def test_2026_capacity_matches_user_table():
    plans = list(RocMonthlyCapacity.objects.order_by("month"))
    assert len(plans) == 12
    assert [p.capacity_hours for p in plans] == [
        2560,
        2400,
        2640,
        2640,
        2688,
        2816,
        2944,
        2688,
        2816,
        2640,
        2688,
        2944,
    ]
    for plan in plans:
        assert plan.capacity_hours == (
            plan.resources * plan.working_days * plan.hours_per_day
        ) - (80 if plan.month == date(2026, 1, 1) else 0)
    assert sum(p.capacity_hours for p in plans) == Decimal(32464)
    november = next(p for p in plans if p.month == date(2026, 11, 1))
    assert november.resources == 16
    assert november.working_days == 21
    assert november.hours_per_day == 8


def test_month_plan_uses_complete_month_with_partial_actual(monkeypatch):
    run, _ = load(monkeypatch)
    result = monthly_summary("2026-01")
    assert result["capacity"] == 2560
    assert result["resources"] == 15
    assert result["capacity_adjustment"] == -80
    assert result["working_days"] == 22
    assert result["actual"] == pytest.approx(901 / 3600)
    assert result["difference"] == pytest.approx(2560 - 901 / 3600)
    assert result["partial"]
    assert result["services"] == {"RAAS": pytest.approx(901 / 3600)}
    run.end_date = date(2026, 1, 31)
    run.save()
    assert not monthly_summary("2026-01")["partial"]


def test_future_or_unimported_month_is_not_zero_consumption():
    result = monthly_summary("2026-12")
    assert result["capacity"] == 2944
    assert result["actual"] is None
    assert result["difference"] is None
    assert monthly_summary("2025-01")["capacity"] is None
    assert monthly_summary("malformed") is None


def test_internal_hours_included_once(monkeypatch):
    load(monkeypatch)
    RocClockifyEntry.objects.update(service="")
    result = monthly_summary("2026-01")
    assert result["services"][""] == result["actual"]


def test_detail_and_dashboard_share_actual_and_plan(
    client, settings, monkeypatch
):
    from apps.portal.api.serializers import _eva4_card

    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    api = _eva4_card({"month": "2026-01"})
    page = client.get("/operativa/capacidad-roc/?mes=2026-01")
    assert page.context["team_month"] == api["team_month"]
    assert (
        _eva4_card({"month": "2026-01"}, unrestricted=False)["team_month"]
        is None
    )
    filtered = client.get(
        "/operativa/capacidad-roc/?mes=2026-01&persona=person"
    )
    assert filtered.context["team_month"] is None
    assert b"Capacidad asignada del mes" not in filtered.content


def test_roc_month_picker_reads_only_persisted_roc(
    client, settings, monkeypatch
):
    settings.ACCESS_ENFORCED = False
    settings.PORTAL_LOGIN_REQUIRED = False
    load(monkeypatch)
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.legacy_capacity",
        lambda month: (_ for _ in ()).throw(AssertionError("equipo general")),
    )
    response = client.get(
        "/api/v1/screens/operativa/datos/",
        {"bloque": "capacidad", "mes": "2026-01", "equipo": "ROC"},
    )
    assert response.status_code == 200
    summary = response.json()["data"]["roc_capacity"]
    assert summary["actual"] == pytest.approx(901 / 3600)
    assert summary["billable"] == summary["actual"]
    assert summary["entries"] == 1
    assert summary["people_with_hours"] == 1


def test_capacity_does_not_wait_for_eva4(monkeypatch):
    from django.utils import timezone

    from apps.portal.api.serializers import _eva4_card

    load(monkeypatch)
    monkeypatch.setattr(timezone, "localdate", lambda: date(2026, 1, 2))
    result = _eva4_card({"available": False})
    assert result["report"] is None
    assert result["team_month"]["month"] == "2026-01"
    assert result["team_month"]["actual"] == pytest.approx(901 / 3600)
    assert result["team_month"]["capacity"] == 2560


def test_food_excluded_from_all_capacity_views_without_deleting_source(
    client, settings, monkeypatch
):
    from copy import copy

    from apps.portal.services.clockify_capacity import FOOD_PROJECT_ID

    load(monkeypatch)
    food = copy(RocClockifyEntry.objects.get())
    food.pk = None
    food.entry_id = "meal"
    food.project_id = FOOD_PROJECT_ID
    food.project = "Comida"
    food.duration_seconds = 3600
    food.billable = False
    food.save()
    summary = monthly_summary("2026-01")
    assert summary["actual"] == pytest.approx(901 / 3600)
    assert summary["entries"] == 1
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    response = client.get("/operativa/capacidad-roc/?mes=2026-01")
    assert response.context["totals"]["count"] == 1
    assert response.context["hours"] == summary["actual"]
    assert response.context["matrix"].paginator.count == 1
    csv = client.get("/operativa/capacidad-roc/?mes=2026-01&formato=csv")
    assert b"Comida" not in csv.content
    assert RocClockifyEntry.objects.filter(entry_id="meal").exists()

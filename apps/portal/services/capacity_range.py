"""Capacidad del rango inclusivo, con consumos diarios reales de Clockify."""

from calendar import monthrange
from datetime import date, timedelta
from typing import Any

from django.core.cache import cache
from django.utils import timezone

from apps.capacidad.services.team_capacity import build_team_capacity
from apps.portal.schemas import MonthFacturability
from apps.portal.services import operational_results
from apps.portal.services.holidays import count_business_days, mexican_holidays
from core.exceptions import DashboardError, describe_error
from core.sheets.factory import build_sheet_repository


def range_month(
    month: str, first: date, last: date, *, prepare: bool = False
) -> dict[str, Any] | None:
    """Distribuye capacidad mensual; nunca prorratea horas registradas.

    Las correcciones históricas solo tienen un total mensual. Para un mes
    parcial se distribuyen uniformemente entre sus días hábiles y se declara
    la estimación. El mes completo conserva exactamente el total aprobado.
    """
    today = timezone.localdate()
    key = f"portal:capacity-range:v4:{month}:{today.isoformat()}"
    from apps.portal.services.workforce_capacity import enabled, signature

    if enabled(month):
        import json
        from hashlib import sha256

        key += (
            ":hr:"
            + sha256(
                json.dumps(signature(), sort_keys=True).encode()
            ).hexdigest()
        )
    durable = operational_results.enabled()
    team = (
        operational_results.read("capacity", {"month": month})
        if durable
        else cache.get(key)
    )
    if team is None:
        if not prepare or (durable and operational_results.draft() is None):
            return None
        try:
            team = build_team_capacity(
                operational_results.reader()
                if durable
                else build_sheet_repository(),
                month,
                range_data=True,
                require_sync=month <= today.strftime("%Y-%m"),
            )
        except DashboardError as error:
            return {"error": describe_error(error)}
        if durable:
            operational_results.stage("capacity", {"month": month}, team)
        else:
            cache.set(key, team, 300)
    month_first = date.fromisoformat(month + "-01")
    month_last = date(
        month_first.year,
        month_first.month,
        monthrange(month_first.year, month_first.month)[1],
    )
    start, end = max(first, month_first), min(last, month_last)
    holidays = mexican_holidays(start.year)
    days = sum(
        (start + timedelta(days=i)).weekday() < 5
        and start + timedelta(days=i) not in holidays
        for i in range((end - start).days + 1)
    )
    monthly_days = count_business_days(month)
    base = float(team["resumen"]["base"]) * days / monthly_days
    for person in team["personas"]:
        if "capacidadFechas" in person:
            active_days = sum(
                start <= d <= end and d.weekday() < 5 and d not in holidays
                for d in map(date.fromisoformat, person["capacidadFechas"])
            )
            base += (
                min(
                    float(person["capacidadHoras"]),
                    active_days * team["jornada"],
                )
                - float(person["capacidadHoras"]) * days / monthly_days
            )
            continue
        if not person.get("capacidadInicio") and not person.get("capacidadFin"):
            continue
        joined = date.fromisoformat(
            person.get("capacidadInicio") or month_first.isoformat()
        )
        departed = date.fromisoformat(
            person.get("capacidadFin") or month_last.isoformat()
        )
        active_days = sum(
            day.weekday() < 5 and day not in holidays
            for day in (
                start + timedelta(days=i) for i in range((end - start).days + 1)
            )
            if joined <= day <= departed
        )
        base += (
            active_days * team["jornada"]
            - float(person["capacidadHoras"]) * days / monthly_days
        )

    consumed = sum(
        hours
        for day, hours in team["daily_registered"].items()
        if start <= date.fromisoformat(day) <= min(end, today)
    )
    billable = sum(
        hours
        for day, hours in team["daily_billable"].items()
        if start <= date.fromisoformat(day) <= min(end, today)
    )
    partial_month = start != month_first or end != month_last
    fixed_billable = sum(
        hours
        for day, hours in team.get("daily_fixed_billable", {}).items()
        if start <= date.fromisoformat(day) <= min(end, today)
    )
    if not partial_month and end <= today:
        # Conserva exactamente los redondeos publicados por Capacidad instalada.
        consumed = team["resumen"]["registradas"]
        billable = team["resumen"]["facturables"]
    estimated = partial_month and any(
        float(p["capacidadHoras"]) not in (0, monthly_days * team["jornada"])
        for p in team["personas"]
        if not p.get("capacidadInicio")
    )
    return {
        "base": base,
        "consumed": consumed,
        "billable": billable,
        "fixed_billable": fixed_billable,
        "estimated": estimated,
        **(
            {"partial": team["workforce"]["partial"]}
            if team.get("workforce")
            else {}
        ),
    }


def installed_month_facturability(month: str) -> MonthFacturability:
    """Indicador mensual para la gráfica desde Capacidad instalada."""
    from dataclasses import replace

    from apps.portal.services.facturability import build_month_facturability

    first = date.fromisoformat(month + "-01")
    last = date(first.year, first.month, monthrange(first.year, first.month)[1])
    from apps.portal.services.capacity_cutoff import cutoff_for

    cutoff = cutoff_for(month)
    last = min(last, timezone.localdate(), cutoff.date() if cutoff else last)
    empty = build_month_facturability(month, {})
    item = range_month(month, first, last, prepare=True)
    if not item or item.get("error") or item.get("partial"):
        return replace(
            empty, error=(item or {}).get("error", "Capacidad pendiente")
        )
    capacity, billable = item["base"], item["billable"]
    fixed = min(billable, round(item["fixed_billable"], 2))
    variable = billable - fixed
    variable_capacity = max(capacity - fixed, 0)
    return replace(
        empty,
        capacity=round(capacity, 2),
        fixed_hours=round(fixed, 2),
        fixed_percent=round(fixed / capacity * 100, 2) if capacity else None,
        variable_hours=round(variable, 2),
        variable_capacity=round(variable_capacity, 2),
        variable_percent=round(variable / variable_capacity * 100, 2)
        if variable_capacity
        else None,
        global_percent=round(billable / capacity * 100, 2)
        if capacity
        else None,
        free_hours=round(capacity - billable, 2),
        notice=(
            f"Capacidad instalada al {last:%d/%m/%Y}"
            " · días hábiles transcurridos"
            if last.day < monthrange(first.year, first.month)[1]
            else "Capacidad instalada · Bandas/rol y Clockify"
        ),
    )

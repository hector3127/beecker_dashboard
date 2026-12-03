"""Tarifas horarias USD de CrossMargen, exclusivamente del ejercicio 2026."""

import math
from collections.abc import Mapping
from datetime import date
from typing import Any

from core.utils.text import normalize_name


def read_crossmargin_rates(
    rows: list[list[Any]],
) -> dict[str, dict[int, float | None]]:
    """Read real monthly rates; malformed supplied values remain pending."""
    if not rows:
        return {}
    columns = {}
    for index, value in enumerate(rows[0][1:], 1):
        try:
            month = int(str(value).strip())
        except (TypeError, ValueError):
            continue
        if 1 <= month <= 12:
            columns[index] = month
    result: dict[str, dict[int, float | None]] = {}
    for row in rows[1:]:
        if not row or not str(row[0]).strip():
            continue
        name = normalize_name(str(row[0]))
        if name in result:
            raise ValueError(f"Persona duplicada en CrossMargen: {row[0]}")
        rates: dict[int, float | None] = {}
        for index, month in columns.items():
            value = row[index] if index < len(row) else None
            if value is None or str(value).strip() == "":
                continue
            try:
                rate = float(value)
            except (TypeError, ValueError):
                rates[month] = None
                continue
            if math.isfinite(rate) and rate > 0:
                rates[month] = rate
            else:
                rates[month] = None
        result[name] = rates
    return result


def crossmargin_rate(
    rates: Mapping[str, Mapping[int, float | None]], name: str, day: date
) -> tuple[bool, float | None]:
    """Costo real del mes; sin dato mensual se usa la estimación por banda."""
    key = normalize_name(name)
    if day.year != 2026 or key not in rates:
        return False, None
    person_rates = rates[key]
    return (
        (True, person_rates[day.month])
        if day.month in person_rates
        else (False, None)
    )

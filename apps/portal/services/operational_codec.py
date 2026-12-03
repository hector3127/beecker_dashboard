"""Closed JSON codec preserving the dates and containers used by reports."""

from dataclasses import fields
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from apps.datastore.services.evidence_store import canonical_bytes
from apps.portal import schemas

SCHEMAS = {
    cls.__name__: cls
    for cls in (
        schemas.ProjectView,
        schemas.PeriodLabel,
        schemas.HealthCount,
        schemas.PortfolioSummary,
        schemas.TimeCost,
        schemas.DeliveryManagerSummary,
        schemas.DonutSegment,
        schemas.EvaCard,
        schemas.ManagerDetail,
        schemas.ProjectRow,
        schemas.ShareRow,
        schemas.EvaProject,
        schemas.Eva2Project,
        schemas.StageCount,
    )
}


def encode(value: Any) -> Any:
    """Represent containers explicitly so source values cannot mimic tags."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, datetime):
        return ["datetime", value.isoformat()]
    if isinstance(value, date):
        return ["date", value.isoformat()]
    if isinstance(value, Decimal):
        return ["decimal", str(value)]
    if type(value) in SCHEMAS.values():
        return [
            "schema",
            [
                type(value).__name__,
                encode(
                    {
                        field.name: getattr(value, field.name)
                        for field in fields(value)
                    }
                ),
            ],
        ]
    if isinstance(value, dict):
        return ["dict", [[encode(k), encode(v)] for k, v in value.items()]]
    if isinstance(value, (list, tuple, set, frozenset)):
        kind = type(value).__name__
        values = [encode(v) for v in value]
        if kind in {"set", "frozenset"}:
            values.sort(key=canonical_bytes)
        return [kind, values]
    raise ValueError(
        f"Unsupported operational report type: {type(value).__name__}"
    )


def decode(value: Any) -> Any:
    """Restore only known value types; never import classes or execute code."""
    if not isinstance(value, list):
        return value
    kind, raw = value
    if kind == "datetime":
        return datetime.fromisoformat(raw)
    if kind == "date":
        return date.fromisoformat(raw)
    if kind == "decimal":
        return Decimal(raw)
    if kind == "schema":
        name, payload = raw
        if name not in SCHEMAS:
            raise ValueError("Unknown operational schema")
        return SCHEMAS[name](**decode(payload))
    if kind == "dict":
        return {decode(k): decode(v) for k, v in raw}
    values = [decode(v) for v in raw]
    constructors = {
        "list": list,
        "tuple": tuple,
        "set": set,
        "frozenset": frozenset,
    }
    if kind not in constructors:
        raise ValueError("Unknown operational report encoding")
    return constructors[kind](values)

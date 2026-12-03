"""Retain supported native value conversions without executing formulas."""

import re
from datetime import datetime
from typing import Any

from core.utils.dates import SHEETS_EPOCH, to_local_naive

DATE_TEXT = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):(\d{2})(?::(\d{2}))?)?$"
)
NUMBER_TEXT = re.compile(r"^-?\d+(\.\d+)?$")


def native_value(value: Any) -> Any:
    """Keep date serials, numeric fields and booleans used by native readers."""
    if isinstance(value, datetime):
        moment = to_local_naive(value) if value.tzinfo else value
        return (moment - SHEETS_EPOCH).total_seconds() / 86400
    if not isinstance(value, str):
        return value
    match = DATE_TEXT.fullmatch(value)
    if match:
        try:
            year, month, day, hour, minute, second = (
                int(v or 0) for v in match.groups()
            )
            moment = datetime(year, month, day, hour, minute, second)
        except ValueError:
            return value
        return (moment - SHEETS_EPOCH).total_seconds() / 86400
    if value in ("TRUE", "FALSE"):
        return value == "TRUE"
    if NUMBER_TEXT.fullmatch(value):
        amount = float(value)
        return int(amount) if amount.is_integer() else amount
    return value

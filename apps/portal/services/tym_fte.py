"""FTE T&M confirmado por Héctor: horas restantes redondeadas / 168."""

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.utils import timezone


def remaining_fte(
    hours: object, finish: object, today: date | None = None
) -> float | None:
    """Cero si venció; redondeo half-up de horas y de FTE a una decimal."""
    end = None
    for pattern in ("%Y-%m-%d", "%d/%m/%y", "%d/%m/%Y"):
        try:
            end = datetime.strptime(str(finish), pattern).date()
            break
        except ValueError:
            pass
    if end is None:
        return None
    if end < (today or timezone.localdate()):
        return 0.0
    if hours is None or str(hours).strip() == "":
        return None
    try:
        value = Decimal(str(hours))
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    rounded = max(value, Decimal(0)).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
    return float(
        (rounded / Decimal(168)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
    )

"""Date limits exclusive to the financial account page and its APIs."""

from collections.abc import Callable, Mapping
from datetime import date
from functools import wraps
from typing import Any, Concatenate

from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest

from apps.portal.services.executive_period import (
    ExecutivePeriod,
    applied,
    parse,
)

FIRST_DATE = date(2026, 1, 1)


def account_period(query: Mapping[str, Any]) -> ExecutivePeriod:
    """Validate account dates without changing shared period rules."""
    values = dict(query.items())
    if "periodo" not in values:
        if "desde" in values or "hasta" in values:
            values["periodo"] = "rango"
        else:
            values.update(periodo="anio", anio=values.get("anio", 2026))
    period = parse(values)
    if period.start < FIRST_DATE:
        raise ValueError(
            "El periodo financiero por cuenta inicia el 01/01/2026."
        )
    return period


def account_period_view[**P](
    view: Callable[Concatenate[HttpRequest, P], HttpResponse],
) -> Callable[Concatenate[HttpRequest, P], HttpResponse]:
    """Apply the account-only period without changing other page filters."""

    @wraps(view)
    def wrapped(
        request: HttpRequest, /, *args: P.args, **kwargs: P.kwargs
    ) -> HttpResponse:
        try:
            period = account_period(request.GET)
        except (ValueError, TypeError, OverflowError) as error:
            return HttpResponseBadRequest(str(error))
        with applied(period):
            return view(request, *args, **kwargs)

    return wrapped

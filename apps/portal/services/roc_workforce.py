"""ROC membership from HR; monthly ROC calendar stays independently owned."""

from django.db.models import Q

from apps.portal.services.workforce_capacity import population, validate
from core.utils.text import normalize_name


def roster(month):
    """Only ROC personnel with evidenced employment, including no-hour staff."""
    from apps.portal.services.roc_population import CONFIRMED_RESIDENTS

    result = population(month, departments={"roc": "ROC"})
    result[:] = [
        p
        for p in result
        if normalize_name(p["name"]) not in CONFIRMED_RESIDENTS
    ]
    result.metadata["note"] = (
        "Plantilla ROC de Planilla Máster. Calendario mensual ROC confirmado; "
        "sin sustituirlo por días hábiles generales. Comida y residentes "
        "confirmados excluidos. Base individual de mes completo."
    )
    return result


def eligible_entries(rows, people):
    """No fuzzy identity or inherited parent-team assignments."""
    condition = Q(pk__in=[])
    for p in people:
        if p["clockify_id"] and not p["identity_pending"]:
            condition |= Q(
                user_id=p["clockify_id"], entry_date__in=p["capacity_dates"]
            )
    validate(people)
    return rows.filter(condition)

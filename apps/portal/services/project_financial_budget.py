"""Extract explicit USD cost budgets, without deriving them from revenue."""

from apps.datastore.models import SheetSnapshot
from apps.portal.services.opportunity_profitability import number
from apps.portal.services.revenue import REVENUE_STATUSES
from core.utils.text import normalize_name

# "Budget" and "Horas vendidas" are not interpreted as USD cost budgets.
BUDGET_HEADERS = frozenset(
    normalize_name(name)
    for name in (
        "Presupuesto de costo (USD)",
        "Presupuesto de costo USD",
        "Cost Budget (USD)",
        "Cost Budget USD",
    )
)


def read_budget(project_id):
    """Match exact blocks; repeat monthly totals once, never sum them."""
    snapshot = SheetSnapshot.objects.filter(name="DataRevenue").first()
    result = {
        "budget": None,
        "source": "DataRevenue",
        "sourceObservedAt": snapshot.synced_at.isoformat()
        if snapshot
        else None,
        "message": "Falta sincronizar la información de Finanzas.",
    }
    if snapshot is None or not snapshot.rows:
        return result
    headers = [normalize_name(str(cell)) for cell in snapshot.rows[0]]
    columns = [i for i, name in enumerate(headers) if name in BUDGET_HEADERS]
    if not columns:
        result["message"] = (
            "Finanzas no incluye un presupuesto de costo en USD."
        )
        return result
    if len(columns) != 1 or headers.count("project id") != 1:
        result["message"] = "Las columnas del presupuesto no son unívocas."
        return result
    if headers.count("status") != 1:
        result["message"] = "Falta identificar el estatus financiero."
        return result
    column = columns[0]
    project_column, status_column = (
        headers.index("project id"),
        headers.index("status"),
    )
    opportunity_column = (
        headers.index("nombre de la oportunidad")
        if headers.count("nombre de la oportunidad") == 1
        else None
    )
    values, opportunities = set(), set()
    key = project_id.strip().casefold()
    for row in snapshot.rows[1:]:
        if len(row) <= max(project_column, status_column):
            continue
        if str(row[project_column]).strip().casefold() != key:
            continue
        if str(row[status_column]).strip().casefold() not in REVENUE_STATUSES:
            continue
        value = row[column] if len(row) > column else None
        if value is None or str(value).strip() == "":
            continue
        amount = number(value)
        if isinstance(value, bool) or amount is None or amount < 0:
            result["message"] = (
                "Finanzas contiene un presupuesto inválido para este proyecto."
            )
            return result
        values.add(amount)
        if opportunity_column is not None and len(row) > opportunity_column:
            opportunities.add(normalize_name(str(row[opportunity_column])))
    if not values:
        result["message"] = (
            "Finanzas no incluye presupuesto de costo para este bloque."
        )
        return result
    if (
        len(values) != 1
        or len(opportunities) != 1
        or not next(iter(opportunities), "")
    ):
        result["message"] = (
            "El presupuesto tiene valores u oportunidades distintos; "
            "falta conciliarlo en Finanzas."
        )
        return result
    result["budget"] = {
        "amount": str(next(iter(values))),
        "currency": "USD",
        "sourceColumn": str(snapshot.rows[0][column]),
    }
    result["message"] = "Presupuesto de costo publicado por Finanzas."
    return result

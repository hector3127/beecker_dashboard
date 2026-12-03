"""Comparativa ROC mensual, sin reconstruir una plantilla histórica."""

from apps.portal.models import RocMonthlyBudget
from apps.portal.services.roc_monthly_capacity import monthly_summary


def build_summary(month, catalogs):
    """Compara planes mensuales con registros reales del mismo mes."""
    history = []
    budgets = {
        p.month.strftime("%Y-%m"): p for p in RocMonthlyBudget.objects.all()
    }
    for key in sorted(set(catalogs) | set(budgets)):
        catalog = catalogs.get(key, {})
        team = monthly_summary(key)
        capacity, actual = team["capacity"], team["actual"]
        # Servicios es un catálogo de clasificación, no un presupuesto.
        plan = budgets.get(key)
        committed = plan.total_hours if plan else None
        person_hours = (team["working_days"] or 0) * (
            team["hours_per_day"] or 0
        )
        services = []
        names = {"SAAS", "RAAS", "ROC"}
        names.update((catalog or {}).get("services", {}))
        names.update(team["services"])
        for name in sorted(names):
            planned = None
            real = team["services"].get(name, 0) if actual is not None else None
            delta = (
                planned - real
                if planned is not None and real is not None
                else None
            )
            services.append(
                {
                    "service": name or "Sin clasificar / interno",
                    "committed": planned,
                    "actual": real,
                    "difference": delta,
                    "difference_percent": delta / planned * 100
                    if planned and delta is not None
                    else None,
                }
            )
        history.append(
            {
                "month": key,
                "capacity": capacity,
                "committed": committed,
                "service_budgets": plan.services if plan else {},
                "budget_source": plan.source if plan else "",
                "budget_difference": plan.total_hours
                - sum(plan.services.values())
                if plan
                else None,
                "commitment_pending": None,
                "consumption": team.get("consumption"),
                "actual": actual,
                "balance": capacity - actual
                if capacity is not None and actual is not None
                else None,
                "utilization": actual / capacity * 100
                if capacity and actual is not None
                else None,
                "fte_required": committed / person_hours
                if committed is not None and person_hours
                else None,
                "fte_available": team["resources"],
                "fte_consumed": actual / person_hours
                if actual is not None and person_hours
                else None,
                "person_hours": person_hours or None,
                "cut": team["cut"],
                "partial": team["partial"],
                "services": services,
            }
        )
    return {
        "month": month,
        "months": history,
        "population_validated": False,
        "capacity_notice": (
            "Calendario mensual confirmado; residentes excluidos."
        ),
    }

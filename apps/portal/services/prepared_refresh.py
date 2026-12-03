"""Rebuild dependent DB projections after any standalone source publication."""

from collections.abc import Callable
from typing import Any

from apps.portal.services import financial_results, operational_results
from core.exceptions import DashboardError


def refresh(
    report: Callable[[str, str], None],
) -> list[str]:
    """Retain partial reasons and continue independent preparation jobs."""
    from apps.portal.services.commercial_prepared import prepare_known_periods

    jobs: list[tuple[str, Callable[[], list[dict[str, Any]]]]] = []
    if financial_results.enabled():
        jobs.append(("Finanzas", financial_results.prepare_known_periods))
    if operational_results.enabled():
        jobs.append(("Operativa", operational_results.prepare_known_periods))
    if financial_results.enabled():
        jobs.append(("Comercial", prepare_known_periods))
    failures = []
    for name, prepare in jobs:
        report(name, "Preparando resultados desde la base local…")
        try:
            results = prepare()
        except (DashboardError, ValueError) as error:
            failures.append(f"{name}: {error}")
            report(name, str(error))
            continue
        pending = set()
        for result in results:
            if not result.get("ok"):
                pending.add(result.get("error") or "Corte parcial")
        for message in sorted(pending):
            report(name, message)
        report(
            name,
            "Preparación terminada con pendientes."
            if pending
            else "Preparación terminada.",
        )
    return failures

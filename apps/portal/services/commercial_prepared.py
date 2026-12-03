"""Native commercial summaries using synchronized sources and a saved quote."""

from datetime import date
from typing import Any

import requests
from django.db import transaction
from django.utils import timezone

from apps.datastore.services.evidence_store import read_document, store_document
from apps.datastore.services.locks import sync_lock
from apps.portal.models import (
    CommercialRateSnapshot,
    FinancialPreparation,
    OperationalPreparation,
)
from apps.portal.services import operational_results as store
from apps.portal.services.commercial_rates import validate_rates
from apps.portal.services.executive_period import (
    ExecutivePeriod,
    applied,
    bounds,
    current,
)
from apps.portal.services.financial_sources import LocalSheets
from core.data_cache import read_revision
from core.exceptions import DashboardError

RATE_URL = "https://open.er-api.com/v6/latest/USD"


def quote(today: Any) -> CommercialRateSnapshot | None:
    """Retain a valid monthly quote between scheduled synchronizations."""
    return (
        CommercialRateSnapshot.objects.filter(
            day__year=today.year,
            day__month=today.month,
            day__lte=today,
            observed_at__lte=timezone.now(),
        )
        .order_by("-observed_at")
        .select_related("document")
        .first()
    )


def rate_identity() -> str:
    """A new quote or a month rollover invalidates commercial projections."""
    from apps.portal.services.capacity_cutoff import source_date

    row = quote(source_date())
    return row.document_id if row else "missing"


def stored_rates(today: Any) -> Any:
    """Never replace a missing current quote with another month's FX."""
    row = quote(today)
    if row is None:
        raise ValueError(
            "Falta sincronizar una cotización vigente del mes actual."
        )
    return validate_rates(read_document(row.document), today)


def publish_rates(payload: Any, observed_at: Any) -> None:
    """Validate the original source before replacing a previous quote."""
    if not isinstance(payload, dict):
        raise ValueError("Respuesta de cotización inválida.")
    today = timezone.localdate(observed_at)
    validate_rates(payload, today)
    with transaction.atomic():
        CommercialRateSnapshot.objects.update_or_create(
            day=today,
            defaults={
                "observed_at": observed_at,
                "source": RATE_URL,
                "document": store_document(payload),
            },
        )


def sync_rates() -> dict[str, Any]:
    """Explicit source job; no sheet, customer or opportunity data is sent."""
    with sync_lock("commercial:rates", 60) as acquired:
        if not acquired:
            return {
                "ok": False,
                "error": "Sincronización de cotizaciones en curso.",
            }
        response = requests.get(RATE_URL, timeout=(5, 15))
        response.raise_for_status()
        publish_rates(response.json(), timezone.now())
    return {"ok": True, "error": ""}


def read() -> dict[str, Any] | None:
    """Read this exact period/generation/quote, without assembling sources."""
    value = store.read("commercial")
    return dict(value) if value is not None else None


def prepare(*, only_stale: bool = False) -> dict[str, Any]:
    """Publish the unchanged summary only after every input remains stable."""
    from apps.portal.services.executive_commercial import _calculate_summary

    if only_stale and (saved := read()) is not None:
        return _result(saved)
    inputs = store.identity("commercial")
    revision = read_revision()
    with sync_lock("commercial:" + inputs["signature"][:29], 120) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación comercial en curso."}
        try:
            summary = _calculate_summary(reader=LocalSheets())
        except (DashboardError, ValueError) as error:
            return {"ok": False, "error": str(error)}
        if store.identity("commercial") != inputs:
            raise ValueError(
                "Las fuentes comerciales cambiaron durante la preparación."
            )
        with store.preparation_scope() as state:
            store.stage(
                "commercial", {}, summary, complete=_result(summary)["ok"]
            )
            store.publish(state, revision)
    return _result(summary)


def _result(summary: Any) -> dict[str, Any]:
    errors = [
        summary.get(key)
        for key in ("fx_error", "delivery_error")
        if summary.get(key)
    ]
    return {"ok": not errors, "error": "; ".join(errors)}


def prepare_known_periods() -> list[dict[str, Any]]:
    """Refresh known executive periods after local sources are synchronized."""
    periods: set[tuple[date | None, date | None, bool]] = set(
        FinancialPreparation.objects.values_list(
            "start", "end", "explicit_period"
        )
    )
    periods.update(
        OperationalPreparation.objects.filter(kind="commercial").values_list(
            "start", "end", "explicit_period"
        )
    )
    periods.add((*bounds(), current() is not None))
    results = []
    for first, last, explicit in sorted(periods):
        if first is None or last is None:
            continue
        with applied(
            ExecutivePeriod(first, last, "rango") if explicit else None
        ):
            results.append(prepare(only_stale=True))
    return results

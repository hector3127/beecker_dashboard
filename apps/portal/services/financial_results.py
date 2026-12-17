"""Publish complete financial cuts in the DB rather than cache files."""

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.datastore.services.evidence_store import (
    canonical_bytes,
    read_document,
    store_document,
)
from apps.datastore.services.locks import sync_lock
from apps.portal.models import FinancialPreparation, FinancialProjectCost
from apps.portal.services.executive_period import bounds, current
from core.data_cache import read_revision

CALCULATION_VERSION = 3


@dataclass
class Draft:
    """Job-local intermediate values, never visible to page readers."""

    costs: dict[str, Any] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    snapshot: dict[str, Any] = field(default_factory=dict)
    reader: Any = None
    loader: Any = None


_draft: ContextVar[Draft | None] = ContextVar("financial_draft", default=None)


def enabled() -> bool:
    """Allow a gradual migration while keeping nonpersistent installations."""
    return bool(getattr(settings, "FINANCIAL_PREPARED_ENABLED", False))


def draft() -> Draft | None:
    """Return only this job's unpublished calculation state."""
    return _draft.get()


def identity() -> dict[str, Any]:
    """Separate periods, default scope, observation date and source revision."""
    from apps.datastore.models import ClientAlias
    from apps.portal.services.capacity_cutoff import (
        configured_cutoff,
        source_date,
    )

    first, last = bounds()
    values = {
        "start": first,
        "end": last,
        "explicit_period": current() is not None,
        "as_of": min(timezone.localdate(), source_date()),
        "source_revision": read_revision(),
    }
    encoded = {
        k: v.isoformat() if hasattr(v, "isoformat") else v
        for k, v in values.items()
    }
    from apps.portal.services.workforce_capacity import enabled, signature

    if enabled(last.strftime("%Y-%m")):
        encoded["workforce_bands"] = signature()
    values["signature"] = hashlib.sha256(
        canonical_bytes(
            {
                "version": CALCULATION_VERSION,
                "cutoff": configured_cutoff(),
                "account_aliases": list(
                    ClientAlias.objects.filter(manual=True)
                    .order_by("key")
                    .values_list("key", "client__name")
                ),
                **encoded,
            }
        )
    ).hexdigest()
    return values


def published() -> FinancialPreparation | None:
    """A source change makes old results unavailable, without a TTL."""
    return (
        FinancialPreparation.objects.filter(signature=identity()["signature"])
        .select_related("snapshot")
        .first()
    )


def read_snapshot() -> dict[str, Any]:
    """Read only an atomically published snapshot for these exact inputs."""
    state = draft()
    if state is not None:
        return state.snapshot
    saved = published()
    values = dict(read_document(saved.snapshot)) if saved else {}
    if saved:
        from apps.portal.services.commercial_prepared import read

        commercial = read()
        values.pop("commercial", None)
        if commercial is not None:
            values["commercial"] = commercial
    return {
        key: value for key, value in values.items() if key != "_cost_audits"
    }


def read_audit(account: str | None = None) -> Any:
    """Read a prepared account audit without reconstructing project costs."""
    from core.utils.text import normalize_name

    saved = published()
    if saved is None:
        return None
    values = read_document(saved.snapshot)
    return values.get("_cost_audits", {}).get(normalize_name(account or ""))


def read_cost(pid: str) -> Any:
    """Recover full entry evidence, never another period's last-known cost."""
    state = draft()
    if state is not None:
        return state.costs.get(pid.casefold())
    saved = (
        FinancialProjectCost.objects.filter(
            preparation_id=identity()["signature"],
            project_key=pid.casefold(),
            result__isnull=False,
        )
        .select_related("result")
        .first()
    )
    return read_document(saved.result) if saved else None


def read_costs() -> dict[str, Any]:
    """Load all costs once for a request assembling a summary."""
    state = draft()
    if state is not None:
        return dict(state.costs)
    return {
        row.project_key: read_document(row.result)
        for row in FinancialProjectCost.objects.filter(
            preparation_id=identity()["signature"],
            result__isnull=False,
        ).select_related("result")
    }


def record_cost(pid: str, result: Any) -> None:
    """Keep a project's complete evidence in the unpublished job."""
    state = draft()
    if state is None:
        raise ValueError("Prepare financial costs through the financial job.")
    state.costs[pid.casefold()] = result


def cost_error(pid: str) -> str | None:
    """Preserve source-link and tariff errors with the published period."""
    state = draft()
    if state is not None:
        return state.errors.get(pid.casefold())
    return (
        FinancialProjectCost.objects.filter(
            preparation_id=identity()["signature"], project_key=pid.casefold()
        )
        .values_list("error", flat=True)
        .first()
    )


def record_error(pid: str, error: str) -> None:
    """Errors remain explicit rather than becoming zero-cost projects."""
    state = draft()
    if state is not None:
        state.errors[pid.casefold()] = error


@contextmanager
def preparation_scope() -> Iterator[Draft]:
    """Isolate simultaneous jobs and never expose partially prepared rows."""
    state = Draft()
    token = _draft.set(state)
    try:
        yield state
    finally:
        _draft.reset(token)


@transaction.atomic
def publish(inputs: dict[str, Any], state: Draft) -> None:
    """Publish snapshot and all project evidence in a single transaction."""
    if identity() != inputs:
        raise ValueError(
            "Las fuentes cambiaron durante la preparación financiera."
        )
    previous = FinancialPreparation.objects.filter(
        pk=inputs["signature"]
    ).first()
    complete = not state.snapshot.get("query_errors")
    if previous and previous.complete and not complete:
        return
    saved, _ = FinancialPreparation.objects.update_or_create(
        signature=inputs["signature"],
        defaults={
            **{k: v for k, v in inputs.items() if k != "signature"},
            "snapshot": store_document(state.snapshot),
            "complete": complete,
        },
    )
    saved.projects.all().delete()
    FinancialProjectCost.objects.bulk_create(
        [
            FinancialProjectCost(
                preparation=saved,
                project_key=pid,
                project_id=value.get("id", pid),
                result=store_document(value),
                error=state.errors.get(pid, ""),
            )
            for pid, value in state.costs.items()
        ]
        + [
            FinancialProjectCost(
                preparation=saved, project_key=pid, project_id=pid, error=error
            )
            for pid, error in state.errors.items()
            if pid not in state.costs
        ]
    )


def prepare(*, only_stale: bool = False) -> dict[str, Any]:
    """Job entry point; calculations keep their original financial rules."""
    saved = read_snapshot()
    if only_stale and saved:
        return {
            "ok": not saved.get("query_errors"),
            "error": "; ".join(saved.get("query_errors", [])),
        }
    inputs = identity()
    with sync_lock("financial:" + inputs["signature"][:30], 7200) as acquired:
        if not acquired:
            return {
                "ok": False,
                "error": "El periodo financiero ya se está preparando.",
            }
        return _prepare_locked(inputs)


def _prepare_locked(inputs: dict[str, Any]) -> dict[str, Any]:
    """Keep original ranges without forcing remote source refreshes."""
    from apps.portal.services.financial_cache import _prepare_financial
    from core.utils.source_refresh import force_sources

    force_token = force_sources.set(False)
    try:
        with preparation_scope() as state:
            _reuse_version_one_costs(inputs, state)
            result = _prepare_financial()
            if not state.snapshot:
                return result
            _prepare_audits(state)
            publish(inputs, state)
            return result
    finally:
        force_sources.reset(force_token)


def _reuse_version_one_costs(inputs: dict[str, Any], state: Draft) -> None:
    """Reuse validated project costs only for the audit-only upgrade."""
    if CALCULATION_VERSION != 2:
        return
    encoded = {
        key: value.isoformat() if hasattr(value, "isoformat") else value
        for key, value in inputs.items()
        if key != "signature"
    }
    old_signature = hashlib.sha256(
        canonical_bytes({"version": 1, **encoded})
    ).hexdigest()
    for row in FinancialProjectCost.objects.filter(
        preparation_id=old_signature, result__isnull=False
    ).select_related("result"):
        state.costs[row.project_key] = read_document(row.result)


def _prepare_audits(state: Draft) -> None:
    """Preserve the existing global and per-account audit contracts."""
    from apps.portal.services.cost_audit_cache import _coherent_summary
    from apps.portal.services.financial_sources import financial_reader
    from apps.portal.services.project_profitability import add_project_revenue
    from apps.portal.services.revenue_costs import cost_summary
    from core.utils.text import normalize_name

    reader = financial_reader()
    names = {
        str(row[1]).strip()
        for row in reader.read_values("DataRevenue")[1:]
        if len(row) > 1 and str(row[1] or "").strip()
    }
    audits = {}
    for name in [None, *sorted(names)]:
        summary = (
            state.snapshot["costs"]
            if name is None
            else cost_summary(account=name)
        )
        audits[normalize_name(name or "")] = _coherent_summary(
            add_project_revenue(summary, reader, name), name
        )
    state.snapshot["_cost_audits"] = audits


def prepare_known_periods() -> list[dict[str, Any]]:
    """Refresh known financial periods after source synchronization."""
    from apps.portal.services.executive_period import ExecutivePeriod, applied

    periods = set(
        FinancialPreparation.objects.values_list(
            "start", "end", "explicit_period"
        )
    )
    periods.add((*bounds(), current() is not None))
    results = []
    for first, last, explicit in sorted(periods):
        with applied(
            ExecutivePeriod(first, last, "rango") if explicit else None
        ):
            results.append(prepare(only_stale=True))
    return results

"""Prepare operational reports on source updates, not in page requests."""

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.datastore.models import EvaExtraction
from apps.datastore.services.evidence_store import (
    canonical_bytes,
    read_document,
    store_document,
)
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services.executive_period import bounds, current
from apps.portal.services.financial_sources import (
    JobReports,
    LocalFinancialLoader,
    LocalSheets,
    unavailable_client,
)
from apps.portal.services.operational_codec import decode, encode
from core.data_cache import read_revision

VERSION = 1
KINDS = {
    "project_azure",
    "project_ixs",
    "project_aer",
    "project_cost",
    "project_clockify_range",
    "project_clockify_stages",
    "project_clockify_entries",
    "project_clockify_tasks",
    "account_burns",
    "account",
    "account_opps",
    "portfolio",
    "project_base",
    "commercial",
    "executive",
    "executive_summary",
    "capacity",
    "capacity_summary",
    "eva1",
    "eva3",
    "eva4",
    "facturability",
    "investment",
    "manager_history",
    "ops_page",
    "manager_base",
    "manager_extra",
}


@dataclass
class Draft:
    """Unpublished reports and short-lived reuse belong to one job."""

    reader: Any = None
    loader: Any = None
    population: Any = None
    burns: dict[str, Any] = field(default_factory=dict)
    indices: dict[int, Any] = field(default_factory=dict)
    project_rates: dict[tuple[int, int], Any] = field(default_factory=dict)
    blocks: dict[str, tuple[dict[str, Any], Any, bool]] = field(
        default_factory=dict
    )


_draft: ContextVar[Draft | None] = ContextVar("operational_draft", default=None)


def enabled() -> bool:
    """Activate persistent reads only on installations using local sources."""
    return bool(getattr(settings, "OPERATIONAL_PREPARED_ENABLED", False))


def draft() -> Draft | None:
    """Expose only the current preparation's intermediate values."""
    return _draft.get()


def identity(
    kind: str, parameters: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Invalidate results when sources, cut, period or cutoff rules change."""
    if kind not in KINDS:
        raise ValueError("Unknown operational report")
    from apps.portal.services.azure_history import feed_identity
    from apps.portal.services.capacity_cutoff import (
        configured_cutoff,
        source_date,
    )

    parameters = dict(parameters or {})
    if kind == "facturability":
        # Stored metadata makes known cuts discoverable by the next sync.
        # The cut is already part of the signature; preserve legacy hashes.
        parameters.pop("capacity_cutoff", None)
    scoped = kind in {
        "executive",
        "executive_summary",
        "ops_page",
        "commercial",
    }
    if kind == "commercial":
        from apps.portal.services.commercial_prepared import rate_identity

        parameters = {**parameters, "fx": rate_identity()}
    if kind == "portfolio":
        parameters = {**parameters, "time_source": settings.TIME_ENTRY_SOURCE}
    first, last = bounds()
    values = {
        "kind": kind,
        "parameters": parameters,
        "start": first if scoped else None,
        "end": last if scoped else None,
        "explicit_period": current() is not None if scoped else False,
        "as_of": min(timezone.localdate(), source_date()),
        "source_revision": read_revision(),
    }
    encoded = {
        k: v.isoformat() if isinstance(v, date) else v
        for k, v in values.items()
    }
    manual_config: dict[str, Any] = {}
    if settings.PLANILLA_MASTER_SPREADSHEET_ID and kind in {
        "project_base",
        "project_aer",
        "project_cost",
        "account",
        "portfolio",
        "executive",
        "executive_summary",
        "ops_page",
    }:
        manual_config["workforce_cost_reader"] = 1
    if kind in {
        "capacity",
        "capacity_summary",
        "facturability",
        "ops_page",
        "executive",
        "executive_summary",
        "manager_base",
        "manager_extra",
    }:
        from apps.portal.services.workforce_capacity import enabled, signature

        month = str(parameters.get("month") or values["as_of"])[:7]
        if enabled(month):
            manual_config["capacity_workforce"] = signature()
            if kind in {"ops_page", "executive", "executive_summary"}:
                manual_config["roc_workforce_schema"] = 1
            if kind == "facturability":
                manual_config["facturability_workforce_schema"] = 1
    if kind in {"project_base", "project_aer"}:
        from apps.profitability.models import SourceSnapshot
        from apps.profitability.workforce import source_name

        manual_config["project_hours_schema"] = 4
        manual_config["workforce_reference"] = [
            {**row, "synced_at": row["synced_at"].isoformat()}
            for row in SourceSnapshot.objects.filter(
                pk=source_name(settings.PLANILLA_MASTER_SPREADSHEET_ID)
            ).values("revision", "fingerprint", "synced_at", "error")
        ]
    from apps.portal.services.capture_schema import dependencies
    from apps.portal.services.capture_storage import fingerprint

    captures = fingerprint(dependencies(kind, parameters))
    if captures:
        manual_config["database_captures"] = captures
    if kind == "project_cost":
        manual_config["cost_breakdown_schema"] = 2
        if settings.PLANILLA_MASTER_SPREADSHEET_ID:
            from apps.portal.services.workforce_capacity import signature

            manual_config["financial_workforce"] = signature()
    if kind in {"account", "account_opps", "portfolio"}:
        from apps.datastore.models import ClientAlias

        manual_config["account_aliases"] = list(
            ClientAlias.objects.filter(manual=True)
            .order_by("key")
            .values_list("key", "client__name")
        )
    if kind == "project_azure":
        from apps.datastore.models import AzurePanelSnapshot, SheetSnapshot
        from apps.portal.services.azure_connection_state import NAME
        from apps.portal.services.azure_manual_sources import PENDING, SHEETS

        manual_config["azure_manual"] = hashlib.sha256(
            canonical_bytes(
                list(
                    SheetSnapshot.objects.filter(
                        name__in=[*SHEETS, PENDING, NAME]
                    )
                    .order_by("name")
                    .values_list("name", "rows")
                )
            )
        ).hexdigest()
        panel_sources = AzurePanelSnapshot.objects.order_by(
            "project__name"
        ).values_list("project__name", "synced_at", "total_items")
        manual_config["azure_panels"] = hashlib.sha256(
            canonical_bytes(
                [
                    (name, stamp.isoformat(), total)
                    for name, stamp, total in panel_sources
                ]
            )
        ).hexdigest()
    if kind == "project_ixs":
        from apps.datastore.models import SheetSnapshot
        from apps.portal.services.ixs_source_actions import (
            MANUAL_SHEETS as IXS_SHEETS,
        )
        from apps.portal.services.ixs_source_actions import (
            PENDING as IXS_PENDING,
        )

        manual_config["ixs_manual"] = hashlib.sha256(
            canonical_bytes(
                list(
                    SheetSnapshot.objects.filter(
                        name__in=[*IXS_SHEETS, IXS_PENDING]
                    )
                    .order_by("name")
                    .values_list("name", "rows")
                )
            )
        ).hexdigest()
    if kind in {
        "project_aer",
        "project_base",
        "portfolio",
        "executive",
        "executive_summary",
        "ops_page",
        "manager_base",
        "manager_extra",
    }:
        from apps.datastore.models import SheetSnapshot

        resources = dict(
            SheetSnapshot.objects.filter(
                name__in=[
                    "Recursos",
                    "IXS_Recursos_Asignados",
                    "__ixs_manual_pending__",
                ]
            ).values_list("name", "rows")
        )
        dirty = resources.pop("__ixs_manual_pending__", {})
        if dirty.get("@resources"):
            manual_config["resources"] = hashlib.sha256(
                canonical_bytes(
                    {
                        **resources,
                        "pending": {
                            name: dirty[name]
                            for name in ("Recursos", "IXS_Recursos_Asignados")
                            if name in dirty
                        },
                    }
                )
            ).hexdigest()
    if kind in {"project_aer", "ops_page", "manager_extra"}:
        from apps.aer.constants import MANUAL_SHEETS
        from apps.datastore.models import SheetSnapshot
        from apps.portal.services.aer_source_actions import PENDING

        manual_config["aer_manual"] = hashlib.sha256(
            canonical_bytes(
                list(
                    SheetSnapshot.objects.filter(
                        name__in=[*MANUAL_SHEETS, PENDING]
                    )
                    .order_by("name")
                    .values_list("name", "rows")
                )
            )
        ).hexdigest()
    corrections = ""
    if kind == "facturability":
        from apps.datastore.models import FacturabilityCorrection

        corrections = hashlib.sha256(
            canonical_bytes(
                list(
                    FacturabilityCorrection.objects.filter(
                        month=parameters["month"] + "-01"
                    )
                    .order_by("pk")
                    .values_list("payload", flat=True)
                )
            )
        ).hexdigest()
    values["signature"] = hashlib.sha256(
        canonical_bytes(
            {
                "version": VERSION,
                **(
                    {"corrections": corrections}
                    if kind == "facturability"
                    else {}
                ),
                **encoded,
                "source_config": hashlib.sha256(
                    canonical_bytes(
                        {
                            "clockify": settings.CLOCKIFY_WORKSPACE_ID,
                            "sheets": settings.GOOGLE_SPREADSHEET_ID,
                            "azure_feed": feed_identity(),
                            **manual_config,
                        }
                    )
                ).hexdigest(),
                "cutoff": ""
                if kind in {"project_ixs", "project_azure"}
                else configured_cutoff(),
                "closes": bool(settings.EVA_MONTHLY_CLOSES_ENABLED),
            }
        )
    ).hexdigest()
    if kind == "facturability":
        values["parameters"] = {
            **parameters,
            "capacity_cutoff": configured_cutoff(),
        }
    return values


def read(kind: str, parameters: dict[str, Any] | None = None) -> Any:
    """A read never starts work or returns an earlier source generation."""
    inputs = identity(kind, parameters)
    state = draft()
    if state is not None:
        block = state.blocks.get(inputs["signature"])
        if block:
            return block[1]
    saved = (
        OperationalPreparation.objects.filter(pk=inputs["signature"])
        .select_related("document")
        .first()
    )
    return decode(read_document(saved.document)) if saved else None


def _complete(kind: str, parameters: dict[str, Any]) -> bool | None:
    """Inspect readiness without decoding a full projection."""
    signature = identity(kind, parameters)["signature"]
    state = draft()
    if state is not None and signature in state.blocks:
        return state.blocks[signature][2]
    return (
        OperationalPreparation.objects.filter(pk=signature)
        .values_list("complete", flat=True)
        .first()
    )


def stage(
    kind: str, parameters: dict[str, Any], value: Any, *, complete: bool = True
) -> None:
    """Hold a fully computed report until all writes can be committed."""
    state = draft()
    if state is None:
        raise ValueError("Operational reports must be prepared by their job")
    if decode(encode(value)) != value:
        raise ValueError("Operational report round-trip mismatch")
    inputs = identity(kind, parameters)
    state.blocks[inputs["signature"]] = (inputs, value, complete)


def reader() -> Any:
    """One immutable local source set for a preparation."""
    state = draft()
    if state is None:
        return LocalSheets()
    if state.reader is None:
        state.reader = LocalSheets()
    return state.reader


def loader(*, allow_unprepared: bool = False) -> Any:
    """Keep original Clockify matching while forbidding network fallbacks."""
    state = draft()
    if state is None and not allow_unprepared:
        raise ValueError("Operational consumption is pending preparation")
    if state is None or state.loader is None:
        from apps.portal.services.capacity_cutoff import source_date

        local_loader = LocalFinancialLoader(
            reader=reader(),
            client_factory=unavailable_client,
            workspace_id=settings.CLOCKIFY_WORKSPACE_ID,
            today=source_date(),
            cache_store=JobReports(),
            cache_prefix="operational-job",
        )
        if state is None:
            return local_loader
        state.loader = local_loader
    return state.loader


def annual_index(source: Any, year: int) -> Any:
    """Reuse native Decimal aggregation only inside a preparation job."""
    from apps.datastore.services.stored_base import build_hour_index_from_store
    from apps.portal.services.eva4_hours import build_hour_index
    from apps.portal.services.eva4_index import use_store

    state = draft()
    if state is None:
        raise ValueError("EVA 4 is pending preparation")
    if year not in state.indices:
        state.indices[year] = (
            build_hour_index_from_store(year)
            if use_store(year)
            else build_hour_index(
                source.read_values(f"08.Base Clockify {year}"), year
            )
        )
    return state.indices[year]


def eva1_inputs(cut: date) -> Any:
    """Recover projection inputs while retaining the original extraction."""
    value = read("eva1", {"cut": cut.isoformat()})
    if value is None:
        return None
    run = EvaExtraction.objects.filter(pk=value["extraction_id"]).first()
    return run, value["rows"]


def population() -> Any:
    """Reuse only a population belonging to this same period and sources."""
    state = draft()
    if state is not None:
        return state.population
    value = read("executive")
    return value.get("population") if value else None


def summary() -> Any:
    """Read the small overview without decompressing entry-level evidence."""
    saved = read("executive_summary")
    if saved is not None:
        return saved
    bundle = read("executive")
    return bundle["summary"] if bundle else None


def burn(project: dict[str, Any]) -> Any:
    """Keep entry IDs and exact scope dates with every prepared burn."""
    state = draft()
    if state is not None:
        return state.burns.get(project["id"].casefold())
    value = read("executive")
    return (
        value.get("burns", {}).get(project["id"].casefold()) if value else None
    )


@contextmanager
def preparation_scope() -> Iterator[Draft]:
    """Allow baseline validation and isolate concurrent jobs."""
    state = Draft()
    token = _draft.set(state)
    try:
        yield state
    finally:
        _draft.reset(token)


@transaction.atomic
def publish(state: Draft, source_revision: str) -> None:
    """Publish coherent reports only if their input generation survived."""
    if read_revision() != source_revision:
        raise ValueError(
            "Las fuentes cambiaron durante la preparación operativa."
        )
    for inputs, value, complete in state.blocks.values():
        if identity(inputs["kind"], inputs["parameters"]) != inputs:
            raise ValueError("Operational inputs changed during preparation")
        previous = OperationalPreparation.objects.filter(
            pk=inputs["signature"]
        ).first()
        if previous and previous.complete and not complete:
            continue
        OperationalPreparation.objects.update_or_create(
            signature=inputs["signature"],
            defaults={
                **{k: v for k, v in inputs.items() if k != "signature"},
                "document": store_document(encode(value)),
                "complete": complete,
            },
        )


def prepare(
    *,
    month: str | None = None,
    cut: date | None = None,
    only_stale: bool = False,
) -> dict[str, Any]:
    """Prepare the executive summary and current EVA reports from local data."""
    from apps.portal.services.capacity_cutoff import source_date
    from apps.portal.services.eva4 import _calculate_eva4
    from apps.portal.services.executive_operations import _prepare_operations
    from apps.portal.services.summary_inventory import inventory_rows
    from core.exceptions import DashboardError
    from core.utils.source_refresh import force_sources

    month = month or source_date().strftime("%Y-%m")
    cut = cut or source_date()
    requested: tuple[tuple[str, dict[str, Any]], ...] = (
        ("executive", {}),
        ("executive_summary", {}),
        ("eva1", {"cut": cut.isoformat()}),
        ("eva3", {}),
        ("eva4", {"month": month}),
    )
    if only_stale:
        flags = [_complete(k, p) for k, p in requested]
        if all(flag is not None for flag in flags):
            return {
                "ok": all(flags),
                "error": "" if all(flags) else "Datos parciales preparados.",
            }
    inputs = identity("executive")
    with sync_lock("operational:" + inputs["signature"][:28], 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación operativa en curso."}
        token = force_sources.set(False)
        try:
            with preparation_scope() as state:
                if not only_stale or _complete("eva3", {}) is None:
                    _prepare_eva3()
                result: dict[str, Any] = (
                    {"ok": True, "error": ""}
                    if only_stale and _complete("executive", {}) is not None
                    else _prepare_operations()
                )
                if _complete("executive_summary", {}) is None:
                    saved = read("executive")
                    if saved is not None:
                        stage(
                            "executive_summary",
                            {},
                            saved["summary"],
                            complete=not saved["summary"].get("partial", False),
                        )
                from apps.datastore.models import ClockifyMonthSync
                from apps.portal.services.operational_sources import (
                    legacy_capacity,
                )

                for synced in ClockifyMonthSync.objects.filter(
                    month__year=cut.year
                ):
                    legacy_capacity(synced.month.strftime("%Y-%m"))
                if (
                    not only_stale
                    or _complete("eva1", {"cut": cut.isoformat()}) is None
                ):
                    run, rows = inventory_rows(cut=cut, eva_active=True)
                    stage(
                        "eva1",
                        {"cut": cut.isoformat()},
                        {
                            "extraction_id": run.pk if run else None,
                            "rows": rows,
                        },
                        complete=run is not None,
                    )
                if (
                    not only_stale
                    or _complete("eva4", {"month": month}) is None
                ):
                    try:
                        report = _calculate_eva4(month)
                        stage("eva4", {"month": month}, report)
                    except (DashboardError, ValueError) as error:
                        stage(
                            "eva4",
                            {"month": month},
                            {"available": False, "error": str(error)},
                            complete=False,
                        )
                partial = [
                    inputs["kind"]
                    for inputs, _, complete in state.blocks.values()
                    if not complete
                ]
                partial.extend(
                    k for k, p in requested if _complete(k, p) is False
                )
                if partial:
                    result = {
                        "ok": False,
                        "error": "; ".join(
                            filter(
                                None,
                                [
                                    result.get("error"),
                                    "Datos parciales: "
                                    + ", ".join(sorted(set(partial))),
                                ],
                            )
                        ),
                    }
                publish(state, inputs["source_revision"])
                return result
        finally:
            force_sources.reset(token)


def _prepare_eva3() -> None:
    """Use the native MPB summary and native two-project consumption rules."""
    from apps.ejecutivo.rpc import _calculate_aer_tym_summary
    from apps.ejecutivo.services.aer_tym_consumption import (
        build_consumption_items,
    )
    from apps.portal.services.capacity_cutoff import source_date

    summary = _calculate_aer_tym_summary(reader())
    ids = [row["idProyecto"] for row in summary["filas"]]
    items = []
    for offset in range(0, len(ids), 2):
        items.extend(
            build_consumption_items(
                ids[offset : offset + 2],
                summary["filas"],
                lambda pid, dates: loader().load_project(pid, dates),
                source_date(),
            )
        )
    stage(
        "eva3",
        {},
        {"summary": summary, "items": items},
        complete=all("error" not in item for item in items),
    )


def prepare_known_periods() -> list[dict[str, Any]]:
    """Refresh previously requested periods and cuts after source updates."""
    from apps.portal.services.capacity_cutoff import source_date
    from apps.portal.services.executive_period import ExecutivePeriod, applied

    periods = set(
        OperationalPreparation.objects.filter(kind="executive").values_list(
            "start", "end", "explicit_period"
        )
    )
    periods.add((*bounds(), current() is not None))
    results = []
    for first, last, explicit in sorted(periods):
        if first is None or last is None:
            continue
        if first > source_date():
            continue
        with applied(
            ExecutivePeriod(first, last, "rango") if explicit else None
        ):
            results.append(prepare(only_stale=True))
    from apps.datastore.models import ClockifyMonthSync

    months = {
        row["month"]
        for row in OperationalPreparation.objects.filter(
            kind="eva4"
        ).values_list("parameters", flat=True)
    }
    months.update(
        month.strftime("%Y-%m")
        for month in ClockifyMonthSync.objects.values_list("month", flat=True)
    )
    cuts = {
        date.fromisoformat(row["cut"])
        for row in OperationalPreparation.objects.filter(
            kind="eva1"
        ).values_list("parameters", flat=True)
    }
    with applied(None):
        results.append(
            _prepare_month_reports(
                sorted(
                    m for m in months if m <= source_date().strftime("%Y-%m")
                )
            )
        )
        for cut in sorted(cuts):
            if cut > source_date():
                continue
            results.append(prepare(cut=cut, only_stale=True))
        from apps.portal.services.operational_details import (
            prepare_details,
            prepare_known_facturability_cuts,
        )

        results.append(prepare_known_facturability_cuts())
        results.append(prepare_details(only_stale=True))
        from apps.portal.services.operational_pages import prepare_pages

        results.append(prepare_pages(only_stale=True))
        from apps.portal.services.entity_prepared import (
            prepare as prepare_entities,
        )

        results.append(prepare_entities(only_stale=True))
        from apps.portal.services.account_batch_results import (
            prepare as prepare_batches,
        )

        results.append(prepare_batches(only_stale=True))
        from apps.portal.services.project_clockify_results import (
            prepare as prepare_project_clockify,
        )

        results.append(prepare_project_clockify(only_stale=True))
        from apps.portal.services.aer_project_results import (
            prepare as prepare_aer,
        )

        results.append(prepare_aer(only_stale=True))
        from apps.portal.services.ixs_project_results import (
            prepare as prepare_ixs,
        )

        results.append(prepare_ixs(only_stale=True))
        from apps.portal.services.project_azure_results import (
            prepare as prepare_azure,
        )

        results.append(prepare_azure(only_stale=True))
    return results


def _prepare_month_reports(months: list[str]) -> dict[str, Any]:
    """Keep historical selectors available and reuse each annual index once."""
    from apps.portal.services.eva4 import _calculate_eva4
    from core.exceptions import DashboardError
    from core.utils.source_refresh import force_sources

    revision = read_revision()
    failures = []
    with sync_lock("operational:eva4-months", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación EVA 4 en curso."}
        token = force_sources.set(False)
        try:
            with preparation_scope() as state:
                for month in months:
                    complete = _complete("eva4", {"month": month})
                    if complete is not None:
                        if not complete:
                            failures.append(
                                month + ": datos parciales preparados."
                            )
                        continue
                    try:
                        report = _calculate_eva4(month)
                        stage("eva4", {"month": month}, report)
                    except (DashboardError, ValueError) as error:
                        failures.append(month + ": " + str(error))
                        stage(
                            "eva4",
                            {"month": month},
                            {"available": False, "error": str(error)},
                            complete=False,
                        )
                publish(state, revision)
        finally:
            force_sources.reset(token)
    return {"ok": not failures, "error": "; ".join(failures)}

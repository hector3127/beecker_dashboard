"""Compose scoped pages from DB projections, preserving native builders."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from copy import copy, deepcopy
from typing import Any

from django.core.cache import cache
from django.http import Http404
from django.test import RequestFactory
from django.utils import timezone

from apps.access.checks import scope_for, trust
from apps.access.scope import AccessScope
from apps.datastore.services.locks import sync_lock
from apps.portal.services import operational_results as store
from apps.portal.services.operational_details import selection_parameters
from core.data_cache import read_revision


class Memory:
    """Native block assembly only; never a shared or persistent cache."""

    def __init__(self) -> None:
        self.values: dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        """Return independent values like the previous serialized backend."""
        return deepcopy(self.values.get(key, default))

    def set(self, key: str, value: Any, timeout: Any = None) -> None:
        """Keep patches only for this invocation of the native builders."""
        self.values[key] = deepcopy(value)

    def get_many(self, keys: list[str]) -> dict[str, Any]:
        """Merge independent native patches without leaking mutable state."""
        return {key: self.get(key) for key in keys if key in self.values}


_memory: ContextVar[Memory | None] = ContextVar(
    "operational_page_memory", default=None
)


def active() -> bool:
    """Native builders are already running in an isolated composition."""
    return _memory.get() is not None


def storage() -> Any:
    """Keep legacy backends for installations outside the DB mode."""
    value = _memory.get()
    if value is not None:
        return value
    return Memory() if store.enabled() else cache


@contextmanager
def composition() -> Iterator[Memory]:
    """Never retain request/user objects or patches between requests."""
    value = Memory()
    token = _memory.set(value)
    try:
        yield value
    finally:
        _memory.reset(token)


def parameters(request: Any) -> dict[str, Any]:
    """Separate scopes and raw filters without ambiguous string joining."""
    from apps.portal import views

    return {
        "service": request.GET.get("servicio", ""),
        "client": request.GET.get("cuenta", ""),
        "projects": sorted(views._ops_project_ids(request)),
        "scope": scope_for(request).signature(),
    }


def snapshot(request: Any) -> dict[str, Any]:
    """Read a prepared context or compose an unprepared filter read-only."""
    saved = store.read("ops_page", parameters(request))
    return saved if saved is not None else _compose(request)


def _compose(request: Any) -> dict[str, Any]:
    """Run the original stages with an ephemeral assembly buffer."""
    from apps.portal import views
    from apps.portal.services.eva_loader import load_eva1
    from apps.portal.services.operational_sources import legacy_capacity

    with composition() as memory:
        memory.set(
            "portal:ops:investment:v6",
            views._operativa_investment(None, load_eva1(enrich=False)),
        )
        memory.set(
            "portal:ops:capacity:v12",
            legacy_capacity(timezone.localdate().strftime("%Y-%m")),
        )
        latest = {}
        errors = {}
        for stage in ("", "eva4", "eva3", "inversion", "capacidad"):
            staged_request = copy(request)
            staged_request.GET = request.GET.copy()
            staged_request.GET["bloque"] = stage
            staged_request.GET["actualizar"] = "1"
            result = views.operativa_block_context(staged_request)
            if "summary" in result:
                latest = result
            if result.get("block_error"):
                errors[stage or "base"] = result["block_error"]
        result = views._operativa_snapshot(request) or latest
        pending = [
            stage
            for stage in views._OPS_BLOCKS
            if not memory.get(views._operativa_fresh_key(request, stage))
        ]
        return {
            **result,
            "pending_blocks": ",".join(pending),
            "async_operativa": bool(pending),
            "_block_errors": errors,
        }


def context(request: Any) -> dict[str, Any]:
    """The snapshot and billing can render immediately without file markers."""
    from apps.portal import views

    value = snapshot(request)
    billing = views.operations_summary_data(
        team="ROC" if request.GET.get("servicio") == "ROC" else ""
    )
    return {
        **value,
        "operations_summary": billing,
        "summary_fresh": bool(billing and not billing.errors),
    }


def block(request: Any) -> dict[str, Any]:
    """Keep all existing block endpoints and their individual errors."""
    stage = request.GET.get("bloque", "")
    value = snapshot(request)
    value.pop("block_error", None)
    error = value.get("_block_errors", {}).get(stage or "base")
    return {
        **value,
        "refresh_block": stage,
        **({"block_error": error} if error else {}),
    }


def manager_parameters(slug: str, scope: AccessScope) -> dict[str, Any]:
    """A prepared manager base always belongs to an exact visibility scope."""
    return {"slug": slug, "scope": scope.signature()}


def manager_state(slug: str, stage: str, scope: AccessScope) -> Any:
    """Reuse prepared stages; missing stages retain native read-only work."""
    from apps.portal import views

    params = manager_parameters(slug, scope)
    with composition() as memory:
        base = store.read("manager_base", params)
        if base is not None:
            memory.set(views._dm_key(slug, "base", scope), base)
        elif stage:
            base = views._dm_base(slug, scope)
        if base is None:
            return None, None, None
        extra = store.read("manager_extra", params)
        if extra is not None:
            memory.set(views._dm_key(slug, "inv", scope), extra)
        history = store.read(
            "manager_history",
            {
                "manager": base["manager_name"],
                **selection_parameters(base["sources"].values()),
            },
        )
        if history is not None:
            memory.set(views._dm_key(slug, "horas", scope), history)
        base, extra, history = views.dm_state(slug, stage, scope)
        assert base is not None  # A visible base was loaded above.
        if store.draft() is not None:
            store.stage(
                "manager_base", params, base, complete=not base.get("error")
            )
            if extra is not None:
                store.stage(
                    "manager_extra",
                    params,
                    extra,
                    complete=bool(extra["investment"].get("complete")),
                )
        return base, extra, history


def prepare_pages(*, only_stale: bool = False) -> dict[str, Any]:
    """Prepare common service views and manager bases after source updates."""
    from apps.portal import views
    from core.exceptions import DashboardError

    revision = read_revision()
    failures = []
    with sync_lock("operational:pages", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación de pantallas en curso."}
        with store.preparation_scope() as state:
            factory = RequestFactory()
            default = None
            for service in ("", "ROC", "AER", "TYM", "IXB", "RAAS", "SAAS"):
                request = trust(
                    factory.get("/operativa/", {"servicio": service})
                )
                params = parameters(request)
                value = store.read("ops_page", params) if only_stale else None
                if value is None:
                    value = _compose(request)
                    complete = not (
                        value.get("source_errors") or value["pending_blocks"]
                    )
                    store.stage("ops_page", params, value, complete=complete)
                if value.get("source_errors") or value["pending_blocks"]:
                    failures.append("Operativa " + (service or "general"))
                if not service:
                    default = value
            for manager in (default or {}).get("managers", []):
                try:
                    manager_state(
                        manager.slug, "base", AccessScope.everything()
                    )
                    _, extra, history = manager_state(
                        manager.slug, "inv", AccessScope.everything()
                    )
                    _, extra, history = manager_state(
                        manager.slug, "horas", AccessScope.everything()
                    )
                    if (
                        not extra
                        or not extra["investment"].get("complete")
                        or not history
                        or not history.get("complete")
                    ):
                        failures.append(manager.name)
                except (
                    DashboardError,
                    Http404,
                    views.ManagerUnavailableError,
                ) as error:
                    failures.append(manager.name + ": " + str(error))
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(failures)}

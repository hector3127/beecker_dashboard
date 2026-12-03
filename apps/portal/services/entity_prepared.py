"""Native account, portfolio and project reads without shared file caches."""

from collections.abc import Callable
from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.azure_devops.exceptions import AzureDevOpsRequestError
from apps.datastore.models import Client
from apps.datastore.services import azure_store
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services.operational_pages import Memory
from core.data_cache import read_revision
from core.exceptions import DashboardError
from core.time_entries.models import TimeEntryBatch


class StoredAzure:
    """Only synchronized Azure facts; a missing import never invokes HTTP."""

    def list_project_names(self) -> Any:
        """Use the same names as the native stored gateway."""
        value = azure_store.read_project_names()
        if value is None:
            raise AzureDevOpsRequestError("Falta sincronizar Azure.")
        return value

    def list_iterations(self, name: str) -> Any:
        """Retain missing iteration coverage as an explicit source error."""
        value = azure_store.read_iterations(name)
        if value is None:
            raise AzureDevOpsRequestError(
                "Falta sincronizar iteraciones Azure."
            )
        return value

    def list_work_items(self, name: str) -> Any:
        """Read work items without gateway file caches or credential setup."""
        value = azure_store.read_work_items(name)
        if value is None:
            raise AzureDevOpsRequestError("Falta sincronizar work items Azure.")
        return value


def account(client: str) -> dict[str, Any]:
    """Prepared per-account content; authorization remains in its endpoint."""
    saved = store.read("account", {"client": client})
    return dict(saved) if saved is not None else _account(client)


def opportunities(client: str) -> dict[str, Any]:
    """Keep the account opportunity protocol without a remembered sheet file."""
    saved = store.read("account_opps", {"client": client})
    return dict(saved) if saved is not None else _opportunities(client)


def portfolio() -> dict[str, Any]:
    """Read an exact portfolio or calculate locally without publishing."""
    saved = store.read("portfolio")
    return dict(saved) if saved is not None else _portfolio()


def project(project_id: str) -> dict[str, Any]:
    """Unprepared IDs keep the native local builder, without writes on GET."""
    saved = store.read("project_base", {"project_id": project_id})
    return dict(saved) if saved is not None else _project(project_id)


def _account(client: str) -> dict[str, Any]:
    from apps.ejecutivo.services.account_view import build_account_view

    try:
        return build_account_view(
            store.reader(), client, Memory(), timezone.localdate()
        )
    except DashboardError:
        return {
            "ok": False,
            "error": (
                "No se pudo conectar con Google Sheets. "
                "Intenta de nuevo en unos momentos."
            ),
        }


def _opportunities(client: str) -> dict[str, Any]:
    from apps.ejecutivo.services.account_view import load_opportunities
    from core.exceptions import describe_error

    try:
        return {
            "ok": True,
            **load_opportunities(store.reader(), client, Memory()),
        }
    except DashboardError as error:
        return {"ok": False, "error": describe_error(error)}


def _portfolio() -> dict[str, Any]:
    from apps.portal.services.portfolio_source import build_project_views
    from core.time_entries.factory import build_time_entry_provider

    reader = store.reader()
    now = timezone.localtime()

    class LocalHours:
        def load_time_entries(self) -> TimeEntryBatch:
            return TimeEntryBatch(
                entries=tuple(store.loader(allow_unprepared=True).load_all())
            )

    try:
        provider = (
            LocalHours()
            if settings.TIME_ENTRY_SOURCE == "clockify"
            else build_time_entry_provider(reader)
        )
        return {
            "projects": build_project_views(
                reader, provider, now.replace(tzinfo=None)
            ),
            "error": "",
            "loaded_at": now,
        }
    except DashboardError as error:
        return {
            "projects": (),
            "error": error.build_message(),
            "loaded_at": now,
        }


def _project(project_id: str) -> dict[str, Any]:
    from apps.ejecutivo.rpc import (
        LazyProjectEntries,
        _calculate_executive_dashboard,
    )

    reader = store.reader()
    return _calculate_executive_dashboard(
        project_id,
        repository=reader,
        project_loader=LazyProjectEntries(
            reader, store.loader(allow_unprepared=True)
        ),
        azure=StoredAzure(),
    )


def prepare(
    *,
    clients: list[str] | None = None,
    projects: list[str] | None = None,
    only_stale: bool = False,
) -> dict[str, Any]:
    """Publish selected/known entities, never updating business sources."""
    revision = read_revision()
    if clients is None:
        clients = list(Client.objects.values_list("name", flat=True))
    if projects is None:
        population = store.population()
        if population is None:
            from apps.portal.services.executive_population import (
                population as load_population,
            )

            population = load_population(reader=store.reader())
        projects = [row["id"] for row in population]
    requested: set[tuple[str, str]] = set()
    for row in OperationalPreparation.objects.filter(
        kind__in=["account", "account_opps", "project_base"]
    ).values("kind", "parameters"):
        params = row["parameters"]
        requested.add(
            (
                row["kind"],
                params.get("project_id", "")
                if row["kind"] == "project_base"
                else params.get("client", ""),
            )
        )
    requested.update(
        (kind, client.strip())
        for client in clients or []
        for kind in ("account", "account_opps")
        if client.strip()
    )
    requested.update(
        ("project_base", pid.strip()) for pid in projects or [] if pid.strip()
    )
    requested.add(("portfolio", ""))
    failures = []
    with sync_lock("operational:entities", 7200) as acquired:
        if not acquired:
            return {
                "ok": False,
                "error": "Preparación de cuentas/proyectos en curso.",
            }
        with store.preparation_scope() as state:
            for kind, selected in sorted(requested):
                params = (
                    {"client": selected}
                    if kind in {"account", "account_opps"}
                    else {"project_id": selected}
                    if kind == "project_base"
                    else {}
                )
                ready = store._complete(kind, params) if only_stale else None
                if ready is not None:
                    if not ready:
                        failures.append(kind + ": " + selected)
                    continue
                builders: dict[str, Callable[[str], dict[str, Any]]] = {
                    "account": _account,
                    "account_opps": _opportunities,
                    "project_base": _project,
                    "portfolio": lambda _: _portfolio(),
                }
                value = builders[kind](selected)
                if kind == "project_base":
                    complete = bool(
                        value.get("proyecto") and not value.get("errorServidor")
                    )
                elif kind == "portfolio":
                    complete = not value.get("error")
                else:
                    complete = bool(value.get("ok"))
                store.stage(kind, params, value, complete=complete)
                if not complete:
                    failures.append(kind + ": " + selected)
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(failures)}

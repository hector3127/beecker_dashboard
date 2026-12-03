"""Native batch selection with per-account burns prepared from local facts."""

from typing import Any

from django.utils import timezone

from apps.datastore.models import Client
from apps.datastore.services.locks import sync_lock
from apps.ejecutivo.services import account_actions, account_view
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services.account_source_actions import persist_burns
from apps.portal.services.operational_pages import Memory
from core.data_cache import read_revision
from core.exceptions import DashboardError, describe_error


def load(
    client: object,
    offset: object,
    limit: object,
    pending_ids: object,
    *,
    write_sources: bool = True,
) -> dict[str, Any]:
    """Opening a batch preserves the native selection and MPB write behavior."""
    clean = str(client or "").strip()
    revision = read_revision()
    reader = store.reader()
    saved = store.read("account_burns", {"client": clean})
    loaders: list[Any] = []

    def entries(pid: str, dates: Any) -> Any:
        if not loaders:
            loaders.append(store.loader(allow_unprepared=True))
        return loaders[0].load_project(pid, dates)

    def persist(values: Any) -> None:
        if write_sources:
            persist_burns(reader, client, values, revision)

    try:
        return account_actions.load_account_consumption(
            (reader, reader),
            (client, offset, limit, pending_ids),
            entries,
            timezone.localdate(),
            Memory(),
            prepared_items=saved,
            persist=persist,
        )
    except DashboardError as error:
        return {"ok": False, "error": describe_error(error), "items": []}


def calculate(client: str) -> dict[str, Any]:
    """Compute native item values without publishing or writing MPB."""
    reader = store.reader()
    projects = account_actions.consumption_projects(
        reader, client, Memory(), timezone.localdate()
    )
    loaders: list[Any] = []

    def entries(pid: str, dates: Any) -> Any:
        if not loaders:
            loaders.append(store.loader(allow_unprepared=True))
        return loaders[0].load_project(pid, dates)

    return {
        account_view.normalize_value(
            project["id"]
        ): account_actions.consumption_item(
            (project["id"], project), entries, timezone.localdate(), []
        )
        for project in projects
    }


def prepare(
    *, clients: list[str] | None = None, only_stale: bool = False
) -> dict[str, Any]:
    """Prepare known accounts after source sync, without source-side writes."""
    revision = read_revision()
    selected = set(
        clients
        if clients is not None
        else Client.objects.values_list("name", flat=True)
    )
    selected.update(
        row["client"]
        for row in OperationalPreparation.objects.filter(
            kind__in=["account_burns", "account", "account_opps"]
        ).values_list("parameters", flat=True)
    )
    selected = {client.strip() for client in selected if client.strip()}
    failures = []
    with sync_lock("operational:account-burns", 7200) as acquired:
        if not acquired:
            return {
                "ok": False,
                "error": "Preparación de consumos de cuenta en curso.",
            }
        with store.preparation_scope() as state:
            for client in sorted(selected):
                params = {"client": client}
                ready = (
                    store._complete("account_burns", params)
                    if only_stale
                    else None
                )
                if ready is not None:
                    if not ready:
                        failures.append(client)
                    continue
                items = calculate(client)
                complete = all(not item.get("error") for item in items.values())
                store.stage("account_burns", params, items, complete=complete)
                if not complete:
                    failures.append(client)
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(failures)}

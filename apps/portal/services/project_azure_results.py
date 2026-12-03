"""Native Azure project projections using only synchronized full payloads."""

import re
from copy import deepcopy
from datetime import datetime
from typing import Any, cast

from django.conf import settings
from django.utils import timezone

from apps.azure_devops.services.project_raid import build_project_raid
from apps.azure_devops.services.project_resolver import (
    normalize_azure_name,
    resolve_azure_project,
)
from apps.daily import rpc as daily
from apps.daily.services import daily_sheets, ixs_raid
from apps.daily.services.daily_azure_client import DailyAzureClient
from apps.daily.services.ixs_panel import (
    IxsAzure,
    PanelError,
    cache_text,
    load_panel,
)
from apps.datastore.services import azure_panel_store, azure_store
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services.azure_manual_sources import PENDING, SHEETS
from apps.portal.services.ixs_project_results import (
    ProjectionSheets as IxsSheets,
)
from apps.portal.services.operational_pages import Memory
from core.data_cache import read_revision
from core.sheets.protocols import SheetWriter
from core.utils.text import extract_base_id


class Ephemeral(Memory):
    """Native last-complete reuse within this request, never file cache."""

    def delete(self, key: str) -> None:
        """Drop only this invocation's native transient value."""
        self.values.pop(key, None)


class Sheets(IxsSheets):
    """Stage the native progress-sheet ensure without source mutations."""

    def __init__(self, source: Any) -> None:
        self.rows = dict(source.rows)
        for name in SHEETS:
            if name in self.rows:
                self.rows[name] = deepcopy(self.rows[name])
        self.changed: set[str] = set()


def resolved(project: str, active: str, names: list[str]) -> str:
    """Native exact/base resolver and active-project fallback."""
    found = resolve_azure_project(project, names)
    if found:
        return found
    if normalize_azure_name(extract_base_id(active)) == normalize_azure_name(
        extract_base_id(project)
    ):
        return active
    return ""


def context(local: Sheets, *, live: bool = False) -> IxsAzure:
    """Construct the same panel dependencies without a gateway fallback."""
    active = daily.build_store().active_project()
    names = azure_store.read_project_names() or []

    def progress() -> dict[str, Any]:
        now = timezone.now()
        return daily_sheets.load_progress_map(
            daily_sheets.DailySheets(
                local,
                cast(SheetWriter, local),
                now,
                int(now.timestamp() * 1000),
            )
        )

    class LocalClient(DailyAzureClient):
        def send(self, *args: Any, **kwargs: Any) -> Any:
            """A missing DB fact never becomes a background network call."""
            raise PanelError("Falta sincronizar los datos Azure del proyecto.")

    return IxsAzure(
        settings.AZURE_DEVOPS_ORGANIZATION,
        settings.AZURE_DEVOPS_PAT,
        active,
        lambda pid: resolved(pid, active, names),
        lambda: (DailyAzureClient if live else LocalClient)(
            settings.AZURE_DEVOPS_ORGANIZATION, settings.AZURE_DEVOPS_PAT
        ),
        Ephemeral(),
        progress,
        use_store=True,
        local_only=not live,
        scoped_refresh=True,
    )


def source_error(section: str, local: Sheets) -> str:
    """Missing imports and uncertain writes remain explicit, never zeroes."""
    required = (
        {"Pendientes_Daily"}
        if section == "executive_raid"
        else {"WorkItems_Avance"}
    )
    pending = local.rows.get(PENDING, {})
    catalog = local.rows.get("__sheet_ids__", {})
    for name in sorted(required):
        if pending.get(name):
            return f"La hoja {name} tiene cambios pendientes de sincronizar."
        if name in catalog and name not in local.rows:
            return f"Falta sincronizar la hoja {name}."
    return ""


def calculate(
    section: str, project: str, *, now: datetime | None = None
) -> dict[str, Any]:
    """Reuse original builders over full local payloads, without publishing."""
    now = now or timezone.now()
    ms = int(now.timestamp() * 1000)
    local = Sheets(store.reader())
    error = source_error(section, local)
    if error:
        return {"value": {"ok": False, "error": error}, "maintenance": False}
    azure = context(local)
    if section == "executive_raid":

        def raid(name: str) -> Any:
            result = azure_store.read_raid(name)
            if result is None:
                raise PanelError(
                    f"Falta sincronizar el RAID ejecutivo de {name}."
                )
            return result

        value = build_project_raid(
            project,
            azure_store.read_project_names() or [],
            azure.active_project,
            raid
            if azure.organization and azure.personal_access_token
            else None,
            lambda: (
                local.read_as_objects("Pendientes_Daily")
                if local.sheet_exists("Pendientes_Daily")
                else []
            ),
            azure.organization,
        )
    elif section == "raid":
        value = ixs_raid.list_raid(azure, project, False, ms)
    else:
        value = load_panel(azure, project, False, ms)
    return {"value": value, "maintenance": bool(local.changed)}


def read(section: str, project: object, force: bool = False) -> dict[str, Any]:
    """Strict local selection; explicit refresh retains native network flow."""
    pid = str(project or "").strip()
    if force:
        return refresh(section, pid)
    params = {"section": section, "project_id": pid}
    saved = store.read("project_azure", params)
    if saved is None:
        saved = calculate(section, pid)
    if saved["maintenance"]:
        from apps.portal.services.azure_manual_sources import execute

        done = execute(
            lambda sheets: {
                "ok": True,
                "progress": daily_sheets.load_progress_map(sheets),
            }
        )
        if not done.get("ok"):
            return done
        saved = calculate(section, pid)
    return cast(dict[str, Any], saved["value"])


def seed_backup(azure: IxsAzure, project: str) -> None:
    """Retain the six-hour transient fallback using last confirmed DB facts."""
    name = azure.resolve_project(project)
    stored = azure_panel_store.read(name) if name else None
    if stored is None:
        return
    snapshot, items = stored
    now = timezone.now()
    if (now - snapshot.synced_at).total_seconds() > 21600:
        return
    from apps.daily.services.ixs_panel import (
        build_raw_item,
        filter_project_items,
    )

    raw = {
        "totalTeamProject": snapshot.total_items,
        "limitReached": snapshot.total_items > len(items),
        "workItems": [
            build_raw_item(item, azure.organization, name)
            for item in filter_project_items(items, project, name)
        ],
        "obtenidoEn": int(snapshot.synced_at.timestamp() * 1000),
    }
    key = (
        "ixs_panel_azure_v96_"
        + cache_text(f"{azure.organization}_{name}_{project}")
        + "_lastok"
    )
    azure.cache.set(key, raw, 21600)
    prior = calculate("raid", project, now=now)["value"]
    if prior.get("ok"):
        key = "ixs_raid_lastok_v96_" + re.sub(
            r"[^a-zA-Z0-9_-]", "_", f"{azure.organization}_{name}_{project}"
        )
        azure.cache.set(key, {**prior, "obtenidoEn": raw["obtenidoEn"]}, 21600)


def refresh(section: str, project: str) -> dict[str, Any]:
    """The button is still a real download; do not replace it by old reads."""
    local = Sheets(store.reader())
    error = source_error(section, local)
    if error:
        return {"ok": False, "error": error}
    azure = context(local, live=True)
    seed_backup(azure, project)
    ms = int(timezone.now().timestamp() * 1000)
    value = (
        ixs_raid.list_raid(azure, project, True, ms)
        if section == "raid"
        else load_panel(azure, project, True, ms)
    )
    if local.changed:
        from apps.portal.services.azure_manual_sources import execute

        confirmed = execute(
            lambda sheets: {
                "ok": True,
                "progress": daily_sheets.load_progress_map(sheets),
            }
        )
        if not confirmed.get("ok"):
            return confirmed
    return value


def prepare(
    *, projects: list[str] | None = None, only_stale: bool = False
) -> dict[str, Any]:
    """Prepare known selections atomically with their manual/config inputs."""
    from apps.portal.services.project_clockify_results import known_projects

    revision = read_revision()
    initial = store.identity("project_azure")
    selected = known_projects() if projects is None else set(projects)
    selections = [
        {"section": section, "project_id": pid.strip()}
        for pid in selected
        if pid.strip()
        for section in ("panel", "raid", "executive_raid")
    ]
    selections.extend(
        OperationalPreparation.objects.filter(kind="project_azure").values_list(
            "parameters", flat=True
        )
    )
    unique = {(p["section"], p["project_id"]): p for p in selections}
    failures = []
    with sync_lock("operational:project-azure", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación Azure en curso."}
        with store.preparation_scope() as state:
            for _, params in sorted(unique.items()):
                ready = (
                    store._complete("project_azure", params)
                    if only_stale
                    else None
                )
                if ready is not None:
                    if not ready:
                        failures.append(params["project_id"])
                    continue
                value = calculate(params["section"], params["project_id"])
                result = value["value"]
                complete = (
                    bool(result.get("ok"))
                    and not result.get("errorAzure")
                    and not result.get("aviso")
                )
                store.stage("project_azure", params, value, complete=complete)
                if not complete:
                    failures.append(
                        params["section"] + ": " + params["project_id"]
                    )
            if store.identity("project_azure") != initial:
                raise ValueError(
                    "Las fuentes Azure cambiaron durante la preparación."
                )
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(sorted(set(failures)))}

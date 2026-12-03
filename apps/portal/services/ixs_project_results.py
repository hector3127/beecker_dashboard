"""Prepare native IXS manual tabs without changing their source effects."""

from copy import deepcopy
from typing import Any, cast

from django.utils import timezone

from apps.daily.services.ixs_functions import SHEET_FUNCTIONS, call_action
from apps.daily.services.ixs_store import IxsStore, run_safely
from apps.datastore.services.evidence_store import canonical_bytes
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services.aer_project_results import (
    ProjectionSheets as AerSheets,
)
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.ixs_source_actions import MANUAL_SHEETS, PENDING
from core.data_cache import read_revision
from core.sheets.protocols import SheetWriter
from core.utils.js_values import js_or_text

READS = {
    "ixsClienteAccionesLeer": "client",
    "ixsGetAccionesProyecto": "client",
    "ixsListarAccionesPartes": "parts",
    "ixsRecursosLeer": "resources",
    "ixsPlanLeer": "plan",
    "beeComListar": "communications",
}
FUNCTIONS = {
    "client": "ixsClienteAccionesLeer",
    "parts": "ixsListarAccionesPartes",
    "resources": "ixsRecursosLeer",
    "plan": "ixsPlanLeer",
    "communications": "beeComListar",
}
DEPENDENCIES = {
    "client": set(MANUAL_SHEETS)
    - {"Recursos", "IXS_Recursos_Asignados", "IXS_Planeacion", "Comunicados"},
    "parts": set(MANUAL_SHEETS)
    - {"Recursos", "IXS_Recursos_Asignados", "IXS_Planeacion", "Comunicados"},
    "resources": {"Recursos", "IXS_Recursos_Asignados"},
    "plan": {"IXS_Planeacion"},
    "communications": {"Comunicados"},
}


class ProjectionSheets(AerSheets):
    """Stage actual schema and resource-migration effects on a private copy."""

    def __init__(self, reader: LocalSheets) -> None:
        self.rows = dict(reader.rows)
        for name in MANUAL_SHEETS:
            if name in self.rows:
                self.rows[name] = deepcopy(self.rows[name])
        self.changed: set[str] = set()

    def ensure_sheet(self, name: str, headers: Any) -> bool:
        """Match repository ensure semantics, preserving existing rows."""
        created = name not in self.rows
        rows = self.rows.setdefault(name, [])
        first = rows[0][0] if rows and rows[0] else ""
        if first in ("", None):
            if rows:
                rows[0] = list(headers)
            else:
                rows.append(list(headers))
            self.changed.add(name)
        return created

    def delete_sheet(self, name: str) -> None:
        """Keep native migration deletion in the staged result."""
        del self.rows[name]
        self.changed.add(name)


def parameters(section: str, args: tuple[Any, ...]) -> dict[str, str]:
    """Communication is global; native project trimming is preserved."""
    return {
        "section": section,
        "project_id": ""
        if section == "communications"
        else js_or_text(args[0] if args else None).strip(),
    }


def calculate(section: str, project: str) -> dict[str, Any]:
    """Native builders, disposable effects, no remote reads or source writes."""
    source = store.reader()
    catalog = source.rows.get("__sheet_ids__", {})
    missing = sorted(
        name
        for name in DEPENDENCIES[section]
        if name in catalog and name not in source.rows
    )
    if missing:
        return {
            "value": {
                "ok": False,
                "error": "Falta sincronizar la hoja "
                + ", ".join(missing)
                + ".",
            },
            "maintenance": False,
        }
    if set(source.rows.get(PENDING, {})).intersection(DEPENDENCIES[section]):
        return {
            "value": {
                "ok": False,
                "error": "Hay cambios IXS pendientes de sincronizar "
                "desde Sheets.",
            },
            "maintenance": False,
        }
    local = ProjectionSheets(source)
    native = IxsStore(local, cast(SheetWriter, local), timezone.now())
    args = () if section == "communications" else (project,)
    result = run_safely(
        lambda: call_action(SHEET_FUNCTIONS[FUNCTIONS[section]], native, args)
    )
    return {"value": result, "maintenance": bool(local.changed)}


def read(section: str, args: tuple[Any, ...]) -> dict[str, Any]:
    """Prepared selections retain any required native source maintenance."""
    params = parameters(section, args)
    saved = store.read("project_ixs", params)
    if saved is None:
        saved = calculate(section, params["project_id"])
    if saved["maintenance"]:
        from apps.portal.services.ixs_source_actions import execute

        done = execute(
            lambda native, values: call_action(
                SHEET_FUNCTIONS[FUNCTIONS[section]], native, values
            ),
            () if section == "communications" else (params["project_id"],),
            managed=section != "resources",
        )
        if not done.get("ok"):
            return done
        saved = calculate(section, params["project_id"])
    return cast(dict[str, Any], saved["value"])


def prepare(
    *, projects: list[str] | None = None, only_stale: bool = False
) -> dict[str, Any]:
    """Renew current projects and known selections without mutating sources."""
    revision = read_revision()
    initial = store.identity("project_ixs")
    if projects is None:
        from apps.portal.services.project_clockify_results import known_projects

        projects = sorted(known_projects())
    selections = [
        {"section": section, "project_id": pid.strip()}
        for pid in projects
        for section in ("client", "parts", "resources", "plan")
        if pid.strip()
    ]
    selections.append({"section": "communications", "project_id": ""})
    selections.extend(
        OperationalPreparation.objects.filter(kind="project_ixs").values_list(
            "parameters", flat=True
        )
    )
    requested = {canonical_bytes(params): params for params in selections}
    failures = []
    with sync_lock("operational:project-ixs", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación IXS en curso."}
        with store.preparation_scope() as state:
            for _, params in sorted(requested.items()):
                ready = (
                    store._complete("project_ixs", params)
                    if only_stale
                    else None
                )
                if ready is not None:
                    if not ready:
                        failures.append(params["project_id"])
                    continue
                value = calculate(params["section"], params["project_id"])
                complete = bool(value["value"].get("ok"))
                store.stage("project_ixs", params, value, complete=complete)
                if not complete:
                    failures.append(
                        params["section"] + ": " + params["project_id"]
                    )
            if store.identity("project_ixs") != initial:
                raise ValueError(
                    "Las fuentes manuales IXS cambiaron durante la preparación."
                )
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(sorted(set(failures)))}

"""Native AER dashboards prepared locally, with source effects kept explicit."""

from copy import deepcopy
from typing import Any, cast

from django.utils import timezone

from apps.aer.constants import MANUAL_SHEETS
from apps.aer.services import dashboard, risks_actions
from apps.aer.services.manual_store import AerStore
from apps.datastore.services.evidence_store import canonical_bytes
from apps.datastore.services.locks import sync_lock
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services.aer_source_actions import PENDING
from apps.portal.services.financial_sources import LocalSheets
from core.data_cache import read_revision
from core.sheets.protocols import SheetWriter

READS = {
    "getDashboardAERTYMProyecto": "dashboard",
    "getRegistrosClockifyAERRango": "records",
    "getRiesgosAERProyecto": "risks",
    "getAccionesAERProyecto": "actions",
}


class ProjectionSheets(LocalSheets):
    """Record native schema and cleanup effects on a disposable copy."""

    def __init__(self, reader: Any) -> None:
        self.rows = dict(reader.rows)
        for name in MANUAL_SHEETS:
            if name in self.rows:
                self.rows[name] = deepcopy(self.rows[name])
        self.changed: set[str] = set()

    def ensure_sheet(self, name: str, headers: Any) -> bool:
        """Stage the exact header creation requested by the native store."""
        self.rows[name] = [list(headers)]
        self.changed.add(name)
        return True

    def write_cell(self, name: str, row: int, column: int, value: Any) -> None:
        """Stage missing header cells without touching the stored input."""
        values = self.rows[name]
        while len(values) < row:
            values.append([])
        while len(values[row - 1]) < column:
            values[row - 1].append("")
        values[row - 1][column - 1] = value
        self.changed.add(name)

    def delete_row(self, name: str, row: int) -> None:
        """Stage duplicate removal using native row numbers and ordering."""
        del self.rows[name][row - 1]
        self.changed.add(name)


def calculate(
    section: str, project: str, dates: tuple[Any, Any] = ("", "")
) -> dict[str, Any]:
    """Keep native builders and errors without remote source writes."""
    from apps.daily.services.ixs_store import run_safely

    source = store.reader()
    if section != "records" and source.rows.get(PENDING):
        return {
            "value": {
                "ok": False,
                "error": "Hay cambios AER pendientes de sincronizar "
                "desde Sheets.",
            },
            "maintenance": False,
        }
    local = ProjectionSheets(source)
    # Native readers request only schema cells and duplicate deletions.
    aer = AerStore(
        reader=local, writer=cast(SheetWriter, local), now=timezone.now()
    )

    def load() -> dict[str, Any]:
        if section == "risks":
            return risks_actions.get_risks(aer, project)
        if section == "actions":
            return risks_actions.get_actions(aer, project)
        hours = dashboard.safe_hours(
            store.loader(allow_unprepared=True).load_project_hours
        )
        if section == "records":
            return dashboard.entries_in_range(project, dates, hours)
        return dashboard.build_dashboard(aer, project, hours)

    result = run_safely(load)
    return {"value": result, "maintenance": bool(local.changed)}


def parameters(section: str, args: tuple[Any, ...]) -> dict[str, Any]:
    """Retain exact project and range selections for the existing contract."""
    values: dict[str, Any] = {
        "section": section,
        "project_id": str(args[0] or "").strip(),
    }
    if section == "records":
        values["dates"] = [str(v or "") for v in args[1:3]]
    return values


def read(section: str, args: tuple[Any, ...]) -> dict[str, Any]:
    """Serve projections; execute native source maintenance only if required."""
    params = parameters(section, args)
    dates = cast(tuple[Any, Any], tuple(params.get("dates", ["", ""])))
    saved = store.read("project_aer", params)
    saved = (
        saved
        if saved is not None
        else calculate(section, params["project_id"], dates)
    )
    if saved["maintenance"]:
        from apps.portal.services.aer_source_actions import execute

        def maintain(aer: AerStore, _: Any) -> dict[str, Any]:
            aer.ensure_sheets()
            if section in {"dashboard", "risks"}:
                risks_actions.get_risks(aer, params["project_id"])
            if section in {"dashboard", "actions"}:
                risks_actions.get_actions(aer, params["project_id"])
            return {"ok": True}

        done = execute(maintain, ())
        if not done.get("ok"):
            return done
        saved = calculate(section, params["project_id"], dates)
    return cast(dict[str, Any], saved["value"])


def prepare(
    *, projects: list[str] | None = None, only_stale: bool = False
) -> dict[str, Any]:
    """Prepare exact selections without writing schemas or deleting sources."""
    from apps.ejecutivo.rpc import _calculate_aer_tym_summary

    revision = read_revision()
    initial = store.identity("project_aer")
    selected = (
        projects
        if projects is not None
        else [
            row["idProyecto"]
            for row in _calculate_aer_tym_summary(store.reader())["filas"]
        ]
    )
    selections: list[dict[str, Any]] = [
        {"section": section, "project_id": pid.strip()}
        for pid in selected
        for section in ("dashboard", "risks", "actions")
        if pid.strip()
    ]
    selections.extend(
        OperationalPreparation.objects.filter(kind="project_aer").values_list(
            "parameters", flat=True
        )
    )
    requested = {canonical_bytes(params): params for params in selections}
    failures = []
    with sync_lock("operational:project-aer", 7200) as acquired:
        if not acquired:
            return {"ok": False, "error": "Preparación AER en curso."}
        with store.preparation_scope() as state:
            for _, params in sorted(requested.items()):
                ready = (
                    store._complete("project_aer", params)
                    if only_stale
                    else None
                )
                if ready is not None:
                    if not ready:
                        failures.append(params["project_id"])
                    continue
                result = calculate(
                    params["section"],
                    params["project_id"],
                    cast(tuple[Any, Any], tuple(params.get("dates", ["", ""]))),
                )
                complete = bool(result["value"].get("ok")) and result[
                    "value"
                ].get("clockify", {}).get("ok", True)
                store.stage("project_aer", params, result, complete=complete)
                if not complete:
                    failures.append(params["project_id"])
            if store.identity("project_aer") != initial:
                raise ValueError(
                    "Las fuentes manuales AER cambiaron durante la preparación."
                )
            store.publish(state, revision)
    return {"ok": not failures, "error": "; ".join(sorted(set(failures)))}

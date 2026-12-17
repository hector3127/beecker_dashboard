"""Job-local Clockify evidence by month with exact project scopes."""

import calendar
from copy import deepcopy
from datetime import date
from itertools import batched
from threading import Lock
from zoneinfo import ZoneInfo

from django.conf import settings

from apps.clockify.constants import REPORT_TIMEZONE
from apps.clockify.exceptions import ClockifyRequestError
from apps.clockify.services.clockify_client import ClockifyClient
from apps.datastore.services.clockify_sync import (
    build_entry,
    build_month_payload,
    month_range,
)
from apps.portal.services.inventory_clockify import bind_project
from core.exceptions import DashboardError
from core.utils.parallel import map_in_parallel


def report_totals(body):
    """Reject malformed totals instead of treating unknown coverage as zero."""
    totals = body.get("totals") if isinstance(body, dict) else None
    if (
        not isinstance(totals, list)
        or not totals
        or not isinstance(totals[0], dict)
    ):
        raise ValueError("Reporte sin totales verificables")
    count = totals[0].get("entriesCount")
    if type(count) is not int or count < 0:
        raise ValueError("Reporte sin conteo verificable")
    return totals[0]


class InventoryHourBatch:
    """Failed batches retain native reads; nothing is cached across jobs."""

    def __init__(
        self, projects, workspace, synced, cut, progress=lambda text: None
    ):
        self.projects, self.workspace, self.synced, self.cut = (
            projects,
            workspace,
            synced,
            cut,
        )
        self.progress = progress
        self.rows = {}
        self.memo = {}
        self.locks = {}
        self.guard = Lock()
        self.requests = self.months = self.failures = self.completed = 0
        self.summary_requests = 0

    def prefetch(self, groups):
        """Plan remote project-months before requesting evidence."""
        planned = {}
        for group in groups:
            for original in group:
                row = dict(original)
                if (
                    not row.get("fechaInicio")
                    or row["fechaInicio"] > self.cut.isoformat()
                    or not bind_project(row, self.projects)
                ):
                    continue
                end = min(self.cut, date.fromisoformat(row["fechaFin"]))
                for month in month_range(
                    date.fromisoformat(row["fechaInicio"]), end
                ):
                    if month not in self.synced:
                        planned.setdefault(month, set()).add(
                            row["clockify_project_id"]
                        )
        jobs = [
            (month, list(ids))
            for month, providers in sorted(planned.items())
            for ids in batched(sorted(providers), 100)
        ]
        self.months = len(planned)
        self.progress(
            f"EVA / Clockify: {len(jobs)} lotes para {self.months} "
            "meses sin cobertura local."
        )
        results = map_in_parallel(self.download, jobs, 3)
        for result in results:
            if result is not None:
                self.rows.update(result)
        positive = {p for (p, _), rows in self.rows.items() if rows}
        unproved = sorted({p for p, _ in self.rows} - positive)
        # Multi-project reports can omit an inaccessible project. An empty
        # bucket alone does not prove zero: verify its individual scope once.
        proven = map_in_parallel(self.prove_empty, unproved, 3)
        denied = {
            p for p, valid in zip(unproved, proven, strict=True) if not valid
        }
        self.rows = {
            key: rows for key, rows in self.rows.items() if key[0] not in denied
        }

    def prove_empty(self, provider):
        """Require an explicit complete zero for this project's range."""
        months = [m for p, m in self.rows if p == provider]
        first, last = min(months), max(months)
        last = min(
            self.cut,
            last.replace(day=calendar.monthrange(last.year, last.month)[1]),
        )
        payload = build_month_payload(first, 1)
        payload.pop("detailedFilter")
        payload.pop("sortOrder")
        payload["dateRangeEnd"] = f"{last.isoformat()}T23:59:59.999"
        payload["projects"] = {"ids": [provider], "contains": "CONTAINS"}
        payload["summaryFilter"] = {
            "groups": ["PROJECT"],
            "sortColumn": "GROUP",
        }
        try:
            client = ClockifyClient(settings.CLOCKIFY_API_KEY)
            response = client.post_workspace_summary(self.workspace, payload)
            with self.guard:
                self.summary_requests += 1
            if response.status_code >= 300:
                return False
            body = response.json()
            totals = report_totals(body)
            seconds = totals.get("totalTime")
            return (
                totals["entriesCount"] == 0
                and type(seconds) in (int, float)
                and seconds == 0
            )
        except (DashboardError, ValueError, TypeError, KeyError):
            return False

    def download(self, job):
        """Accept valid complete reports, or fall back by project."""
        month, providers = job
        client = ClockifyClient(settings.CLOCKIFY_API_KEY)
        last = min(
            self.cut,
            month.replace(day=calendar.monthrange(month.year, month.month)[1]),
        )
        values = {(provider, month): [] for provider in providers}
        seen = set()
        expected = None
        try:
            for page in range(1, 201):
                payload = build_month_payload(month, page)
                payload["dateRangeEnd"] = f"{last.isoformat()}T23:59:59.999"
                payload["projects"] = {"ids": providers, "contains": "CONTAINS"}
                response = client.post_workspace_report(self.workspace, payload)
                with self.guard:
                    self.requests += 1
                if response.status_code >= 300:
                    raise ClockifyRequestError(
                        "No se pudo leer el lote EVA.",
                        status_code=response.status_code,
                    )
                body = response.json()
                rows = (
                    body.get("timeentries") if isinstance(body, dict) else None
                )
                if not isinstance(rows, list):
                    raise ValueError("Lote sin timeentries")
                count = report_totals(body)["entriesCount"]
                if page == 1:
                    expected = count
                elif count != expected:
                    raise ValueError("El total del lote cambió")
                for raw in rows:
                    if not isinstance(raw, dict):
                        raise ValueError("Lote con registro inválido")
                    identifier = str(raw.get("_id") or raw.get("id") or "")
                    entry = build_entry(raw, month, ZoneInfo(REPORT_TIMEZONE))
                    if (
                        not identifier
                        or identifier in seen
                        or entry.project_id not in providers
                        or not entry.entry_date
                        or not month <= entry.entry_date <= last
                    ):
                        raise ValueError(
                            "Lote con identidad, fechas o páginas inválidas"
                        )
                    seen.add(identifier)
                    values[(entry.project_id, month)].append(raw)
                if len(rows) < payload["detailedFilter"]["pageSize"]:
                    if expected is not None and len(seen) != expected:
                        raise ValueError("Conteo incompleto del lote")
                    return values
            raise ValueError("Lote excede el máximo de páginas")
        except (DashboardError, ValueError, TypeError, KeyError) as error:
            with self.guard:
                self.failures += 1
                status = getattr(error, "status_code", None) or ""
                self.progress(
                    f"EVA / Clockify {month:%Y-%m}: lote no reutilizable "
                    f"({type(error).__name__} {status}); lectura individual."
                )
            return None
        finally:
            with self.guard:
                self.completed += 1
                self.progress(
                    f"EVA / Clockify: lote {self.completed} · "
                    f"{month:%Y-%m} revisado."
                )

    def fetch(self, provider, month, first, last, client):
        """Trim monthly evidence to the exact original request dates."""
        key = (provider, month)
        if key in self.rows:
            result = []
            for raw in self.rows[key]:
                entry = build_entry(raw, month, ZoneInfo(REPORT_TIMEZONE))
                if first <= entry.entry_date <= last:
                    result.append(raw)
            return deepcopy(result), 0
        key = ("detail", provider, first, last)
        return self.once(
            key,
            lambda: client.fetch_detailed_report_counted(
                self.workspace, provider, first, last, REPORT_TIMEZONE
            ),
        )

    def once(self, key, action):
        """Coalesce concurrent identical reads and failures in one job."""
        with self.guard:
            lock = self.locks.setdefault(key, Lock())
        with lock:
            if key in self.memo:
                value = self.memo[key]
                if isinstance(value, Exception):
                    raise value
                return deepcopy(value), 0
            try:
                value, count = action()
            except DashboardError as error:
                self.memo[key] = error
                raise
            self.memo[key] = deepcopy(value)
            return value, count

    def tasks(self, provider, client):
        """Preserve task denials without claiming an old catalogue is fresh."""
        return self.once(
            ("tasks", provider),
            lambda: (client.list_project_tasks(self.workspace, provider), 0),
        )[0]

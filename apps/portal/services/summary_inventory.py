"""Local Summary inventory, independent of EVA eligibility and cuts."""

import re
import time
from datetime import date
from threading import Lock
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.azure_devops.gateway import AzureDevOpsGateway
from apps.clockify.services.clockify_client import ClockifyClient
from apps.datastore.models import (
    AzureHistoryFeed,
    ClockifyMonthSync,
    EvaAzureSource,
    EvaExtraction,
    EvaScopeSnapshot,
)
from apps.datastore.services.clockify_catalog import (
    include_report_projects,
    read_projects,
)
from apps.datastore.services.clockify_store import store_state
from apps.datastore.services.evidence_store import source_storage
from apps.portal.constants import EVA1_EXCLUDED_AZURE_PROJECTS
from apps.portal.services.azure_history import attach_history, feed_identity
from apps.portal.services.eva_azure_source import BUSINESS_ID, candidate_rows
from apps.portal.services.summary_eva_metrics import at_cut, enrich, metric_rows
from apps.portal.services.summary_iterations import (
    calendar_fields,
    iteration_blocks,
)
from core.data_cache import bump_revision, read_revision
from core.exceptions import DashboardError
from core.utils.parallel import map_in_parallel


def extract_summaries(
    *,
    from_local: bool = False,
    with_eva: bool = True,
    progress=lambda text: None,
) -> EvaExtraction:
    """Store every PAT-visible project, without service or closure filters."""
    started = time.perf_counter()
    inputs = read_revision()
    completed = 0
    progress_lock = Lock()
    previous = (
        EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .first()
        if from_local
        else None
    )
    if from_local and previous is None:
        raise ValueError("No hay un inventario local para reprocesar.")
    run = EvaExtraction.objects.create(
        cut=timezone.localdate(),
        started_at=timezone.now(),
        metrics={"kind": "summary_inventory"},
    )
    try:
        gateway = None if from_local else AzureDevOpsGateway()
        if from_local:
            catalog = [
                s.resolved_payload()["summary"]
                for s in EvaAzureSource.objects.filter(
                    extraction=previous
                ).select_related("payload_document")
            ]
        else:
            assert gateway is not None
            catalog = gateway.create_client().list_summary_projects()
        clock_context = None
        clockify_stamp = ""
        local_projects = []
        if with_eva and from_local and settings.CLOCKIFY_STORE_ENABLED:
            workspace = settings.CLOCKIFY_WORKSPACE_ID
            local_projects = read_projects(workspace)
            if local_projects is None:
                local_projects = include_report_projects([], workspace)
        if with_eva and not from_local:
            try:
                workspace = settings.CLOCKIFY_WORKSPACE_ID
                client = ClockifyClient(settings.CLOCKIFY_API_KEY)
                clockify_stamp, months = store_state()
                try:
                    projects = client.list_projects(workspace)
                except DashboardError:
                    if not settings.CLOCKIFY_STORE_ENABLED:
                        raise
                    projects = read_projects(workspace) or []
                clock_context = (
                    include_report_projects(projects, workspace),
                    workspace,
                    frozenset(m for m in months if m < run.cut.replace(day=1))
                    | frozenset(
                        item.month
                        for item in ClockifyMonthSync.objects.select_related(
                            "run"
                        )
                        if settings.CLOCKIFY_STORE_ENABLED
                        and item.run.status == "ok"
                        and timezone.localtime(item.synced_at).date() >= run.cut
                    ),
                )
            except DashboardError:
                pass

        def read(
            project: dict[str, Any],
        ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
            summary = project
            if "description" not in project and gateway is not None:
                summary = gateway.create_client().get_project_summary(
                    project["id"]
                )
            name = str(project["name"])
            match = BUSINESS_ID.match(name.upper())
            base = match[0].split("_", 1)[0] if match else name
            rows = candidate_rows(base, str(summary.get("description") or ""))
            # User rule: / SPRNT 1 (or SPRINT 1) on a change-request
            # heading is redundant. Preserve its original parsed identity.
            for row in rows:
                if match_scope := re.fullmatch(r"(CR\d*)_S1", row["scope"]):
                    row.update(
                        summary_scope=row["scope"],
                        scope=match_scope[1],
                        project_id=f"{base}_{match_scope[1]}",
                        scope_link_evidence="user_rule_ignore_cr_sprint1",
                    )
            try:
                if from_local:
                    tree = project.get("iteration_tree", {})
                    iteration_error = project.get("iteration_error", "")
                else:
                    assert gateway is not None
                    tree = gateway.create_client().get_iteration_tree(
                        project["id"]
                    )
                    iteration_error = ""
            except DashboardError:
                tree, iteration_error = {}, "iteration_extraction_failed"
            summary = {
                **summary,
                "iteration_tree": tree,
                "iteration_error": iteration_error,
            }
            blocks = iteration_blocks(tree)
            # Some trees call the first change request CR, while Summary
            # calls it CR1. Require matching dates and no competing identity.
            first_cr = [r for r in rows if r["scope"] == "CR1"]
            if (
                len(first_cr) == 1
                and "CR" in blocks
                and "CR1" not in blocks
                and not any(r["scope"] == "CR" for r in rows)
            ):
                dates = calendar_fields(blocks["CR"], run.cut)
                row = first_cr[0]
                if (
                    row.get("start")
                    and row.get("finish")
                    and row["start"] == dates["iteration_start"]
                    and row["finish"] == dates["iteration_finish"]
                ):
                    row.setdefault("summary_scope", row["scope"])
                    row.update(
                        scope="CR",
                        project_id=f"{base}_CR",
                        scope_link_evidence="unique_first_cr_matching_dates",
                    )
            known = {r["scope"] for r in rows}
            for code in blocks.keys() - known:
                candidate = candidate_rows(base, "")[0]
                candidate.update(
                    scope=code,
                    project_id=f"{base}_{code}" if code != "BASE" else base,
                )
                candidate["issues"].append("iteration_only_block")
                rows.append(candidate)
            for row in rows:
                row.update(
                    calendar_fields(blocks.get(row["scope"], []), run.cut)
                )
                if iteration_error:
                    row["iteration_issues"].append(iteration_error)
                if (
                    row.get("start")
                    and row.get("iteration_start")
                    and row["start"] != row["iteration_start"]
                ):
                    row["iteration_issues"].append(
                        "summary_iteration_start_difference"
                    )
                if (
                    row.get("finish")
                    and row.get("iteration_finish")
                    and row["finish"] != row["iteration_finish"]
                ):
                    row["iteration_issues"].append(
                        "summary_iteration_finish_difference"
                    )
            if not rows:
                rows = [
                    {
                        "project_id": base,
                        "scope": "BASE",
                        "fields": {},
                        "issues": ["empty_summary"],
                        "ready": False,
                    }
                ]
            if with_eva:
                old_evidence = summary.get("eva_evidence") or {}
                if from_local:
                    items = old_evidence.get("work_items", [])
                    azure_ok = old_evidence.get("azure_ok", False)
                else:
                    assert gateway is not None
                    try:
                        items = gateway.create_client().list_eva_work_items(
                            name
                        )
                        azure_ok = True
                    except DashboardError:
                        items, azure_ok = [], False
                evidence = enrich(rows, summary, items, azure_ok, None, run.cut)
                if from_local:
                    for row in rows:
                        metric = row["eva_metrics"]
                        provider = old_evidence.get("clockify_mapping", {}).get(
                            row["scope"]
                        )
                        if provider:
                            metric["clockify_project_id"] = provider
                            metric["clockify_dedicated_scope"] = (
                                old_evidence.get("clockify_dedicated", {}).get(
                                    row["scope"], False
                                )
                            )
                        row["metrics_observed_date"] = old_evidence.get(
                            "observed_date", ""
                        )
                    at_cut(rows, old_evidence, run.cut, projects=local_projects)
                    evidence = {
                        **old_evidence,
                        "clockify_mapping": {
                            r["scope"]: r["eva_metrics"].get(
                                "clockify_project_id"
                            )
                            for r in rows
                        },
                        "clockify_dedicated": {
                            r["scope"]: r["eva_metrics"].get(
                                "clockify_dedicated_scope", False
                            )
                            for r in rows
                        },
                    }
                else:
                    evidence["observed_date"] = run.cut.isoformat()
                    evidence["clockify_mapping"] = {
                        r["scope"]: r["eva_metrics"].get("clockify_project_id")
                        for r in rows
                    }
                summary["eva_evidence"] = evidence
            nonlocal completed
            with progress_lock:
                completed += 1
                if completed % 25 == 0 or completed == len(catalog):
                    progress(
                        f"EVA / Azure: {completed}/{len(catalog)} "
                        "proyectos leídos."
                    )
            return project, summary, rows

        results = map_in_parallel(read, catalog, 4)
        batch = None
        if with_eva and not from_local and clock_context is not None:
            from apps.portal.services.inventory_hour_batch import (
                InventoryHourBatch,
            )

            batch = InventoryHourBatch(*clock_context, run.cut, progress)
            batch.prefetch(
                [
                    metric_rows(
                        rows,
                        summary["eva_evidence"]["work_items"],
                        summary.get("iteration_tree", {}),
                        run.cut,
                    )
                    for _, summary, rows in results
                ]
            )
            for index, (_, summary, rows) in enumerate(results, 1):
                prior = summary["eva_evidence"]
                evidence = enrich(
                    rows,
                    summary,
                    prior["work_items"],
                    prior["azure_ok"],
                    clock_context,
                    run.cut,
                    reader=batch,
                )
                evidence["observed_date"] = run.cut.isoformat()
                evidence["clockify_mapping"] = {
                    r["scope"]: r["eva_metrics"].get("clockify_project_id")
                    for r in rows
                }
                summary["eva_evidence"] = evidence
                if index % 25 == 0 or index == len(results):
                    progress(
                        f"EVA / métricas: {index}/{len(results)} "
                        "proyectos calculados."
                    )
        if read_revision() != inputs:
            raise ValueError(
                "Las fuentes locales cambiaron durante EVA; vuelve a extraer."
            )
        with transaction.atomic():
            for project, summary, rows in results:
                source = EvaAzureSource.objects.create(
                    extraction=run,
                    azure_id=project["id"],
                    name=project["name"],
                    **source_storage({"summary": summary}),
                )
                # Keep storage identities distinct if candidate scopes repeat.
                # Parser conflicts remain pending, with raw Summary evidence.
                seen: dict[str, int] = {}
                for row in rows:
                    code = row["scope"]
                    seen[code] = seen.get(code, 0) + 1
                    storage_code = (
                        code if seen[code] == 1 else f"{code}#{seen[code]}"
                    )
                    EvaScopeSnapshot.objects.create(
                        source=source,
                        project_id=row["project_id"][:100],
                        scope=storage_code,
                        row=row,
                    )
            run.published = True
            run.finished_at = timezone.now()
            run.metrics = {
                "kind": "summary_inventory",
                "reprocessed_from": previous.pk if previous else None,
                "source_observed_at": (
                    previous.metrics.get("source_observed_at")
                    or (previous.finished_at or previous.started_at).isoformat()
                    if previous
                    else run.started_at.isoformat()
                ),
                "projects": len(results),
                "blocks": sum(len(r[2]) for r in results),
                "iteration_failures": sum(
                    bool(r[1]["iteration_error"]) for r in results
                ),
                "total_seconds": round(time.perf_counter() - started, 3),
                "eva_enriched": with_eva,
                "clockify_requests": sum(
                    r[1].get("eva_evidence", {}).get("clockify_requests", 0)
                    for r in results
                )
                + (
                    batch.requests + batch.summary_requests
                    if batch is not None
                    else 0
                ),
                "clockify_empty_verifications": batch.summary_requests
                if batch is not None
                else 0,
                "clockify_batch_requests": batch.requests
                if batch is not None
                else 0,
                "clockify_batch_months": batch.months
                if batch is not None
                else 0,
                "clockify_failed_batches": batch.failures
                if batch is not None
                else 0,
                "clockify_store_observed_at": clockify_stamp,
                "azure_metric_failures": sum(
                    not r[1].get("eva_evidence", {}).get("azure_ok", False)
                    for r in results
                )
                if with_eva
                else 0,
                "hours_pending_blocks": sum(
                    r.get("eva_metrics", {}).get("hours_pending", True)
                    for _, _, project_rows in results
                    for r in project_rows
                ),
                "azure_pending_blocks": sum(
                    r.get("eva_metrics", {}).get("azure_pending", True)
                    for _, _, project_rows in results
                    for r in project_rows
                ),
            }
            run.save()
            bump_revision()
        return run
    except Exception as error:
        run.finished_at = timezone.now()
        run.issues = [type(error).__name__]
        run.save(update_fields=["finished_at", "issues"])
        raise


def inventory_rows(
    query: str = "",
    cut: date | None = None,
    *,
    source_run: EvaExtraction | None = None,
    use_closes: bool = True,
    eva_active: bool = False,
) -> tuple[EvaExtraction | None, list[dict[str, Any]]]:
    """Read only persisted data; searching never calls Azure."""
    if cut is not None and use_closes:
        from apps.portal.services.eva_monthly_closes import read_monthly_close

        closed = read_monthly_close(cut)
        if closed is not None:
            run, rows = closed
            return run, [
                r
                for r in rows
                if not query or query.casefold() in str(r).casefold()
            ]
    run = source_run or (
        EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .first()
    )
    rows = []
    if run:
        history_feed = AzureHistoryFeed.objects.filter(
            identity=feed_identity()
        ).first()
        # Group sibling scopes so one billable entry cannot fill two rows.
        source_rows: dict[int, list[dict[str, Any]]] = {}
        scope_query = EvaScopeSnapshot.objects.filter(source__extraction=run)
        source_query = EvaAzureSource.objects.filter(
            extraction=run
        ).select_related("payload_document")
        if eva_active:
            for excluded in EVA1_EXCLUDED_AZURE_PROJECTS:
                source_query = source_query.exclude(name__iexact=excluded)
                scope_query = scope_query.exclude(source__name__iexact=excluded)
        if cut is not None:
            eligible = scope_query.filter(
                row__iteration_start__lte=cut.isoformat()
            )
            if eva_active:
                eligible = eligible.filter(
                    row__fields__service__iregex=r"^(IXB|RAAS|SAAS)$"
                )
            else:
                eligible = eligible.filter(
                    row__iteration_finish__gte=cut.isoformat()
                )
            eligible_sources = eligible.values("source_id")
            source_query = source_query.filter(pk__in=eligible_sources)
            scope_query = scope_query.filter(source_id__in=eligible_sources)
        sources = {s.pk: s for s in source_query}
        blocks = list(scope_query.order_by("source__name", "pk"))
        clockify_projects = None
        if settings.CLOCKIFY_STORE_ENABLED and any(
            bool(metric := block.row.get("eva_metrics"))
            and not metric.get("clockify_project_id")
            for block in blocks
        ):
            workspace = settings.CLOCKIFY_WORKSPACE_ID
            clockify_projects = read_projects(workspace)
            if clockify_projects is None:
                clockify_projects = include_report_projects([], workspace)
        for block in blocks:
            source_rows.setdefault(block.source_id, []).append(dict(block.row))
        for source_id, grouped in source_rows.items():
            source = sources[source_id]
            updated_blocks = iteration_blocks(
                source.resolved_payload()["summary"].get("iteration_tree", {})
            )
            for row in grouped:
                if updated_blocks.get(row["scope"]):
                    row["stages"] = updated_blocks[row["scope"]]
            at_cut(
                grouped,
                source.resolved_payload()["summary"].get("eva_evidence", {}),
                cut or timezone.localdate(),
                projects=clockify_projects,
            )
            if cut is not None:
                attach_history(source, grouped, cut, history_feed)
        for block in blocks:
            source = sources[block.source_id]
            row = source_rows[block.source_id].pop(0)
            wi = row.get("eva_metrics", {}).get("wi", {})
            row["metric_stages"] = [
                wi.get(stage, {})
                for stage in (
                    "discovery",
                    "development",
                    "deployment",
                    "general",
                )
            ]
            row.update(
                calendar_fields(
                    row.get("stages", []), cut or timezone.localdate()
                )
            )
            if row.get("business_status") == "Suspendido":
                row["calendar_stage"] = "Suspendido"
            start, finish = row["iteration_start"], row["iteration_finish"]
            if cut is not None:
                if eva_active:
                    service = (
                        str((row.get("fields") or {}).get("service") or "")
                        .strip()
                        .upper()
                    )
                    if service not in {"IXB", "RAAS", "SAAS"}:
                        continue
                    if not start or start > cut.isoformat():
                        continue
                    metric = row.get("eva_metrics") or {}
                    if metric.get("closed") and metric.get("closure_confirmed"):
                        continue
                    if row["calendar_stage"] != "Suspendido":
                        row["calendar_stage"] = (
                            metric.get("status")
                            if not metric.get("azure_pending", True)
                            and metric.get("status")
                            in {"Discovery", "Development", "Deployment"}
                            else row["calendar_stage"]
                        )
                elif not (
                    start and finish and start <= cut.isoformat() <= finish
                ):
                    continue
            row["deviation_days"] = (
                (
                    (cut or timezone.localdate()) - date.fromisoformat(finish)
                ).days
                if finish
                else None
            )
            row["azure_name"] = source.name
            row["azure_state"] = source.resolved_payload()["summary"].get(
                "state", ""
            )
            row["display_id"] = block.project_id
            if row.get("scope") != "BASE" and not block.project_id.endswith(
                "_" + row["scope"]
            ):
                row["display_id"] = block.project_id + "_" + row["scope"]
            if not query or query.casefold() in str(row).casefold():
                rows.append(row)
    return run, rows

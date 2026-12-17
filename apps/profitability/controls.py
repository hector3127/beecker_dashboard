"""Prepared budget controls and ID checks, without changing legacy reports."""

import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.db import transaction

from apps.datastore.models import (
    ClientAlias,
    ClockifyMonthSync,
    ClockifyTimeEntry,
    EvaAzureSource,
    EvaExtraction,
    EvaScopeSnapshot,
)
from apps.portal.services.capacity_cutoff import configured_cutoff, source_date
from apps.portal.services.eva_azure_source import BUSINESS_ID
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.profitability import commercial, operational_estimates
from apps.profitability.models import (
    AnnualRateSchedule,
    CommercialRow,
    ControlSnapshot,
    OperationalEstimateRow,
    SourceSnapshot,
)
from apps.profitability.workforce_costs import (
    REASONS,
    estimate_project,
    project_evidence,
)
from apps.profitability.workforce_rates import WorkforceRates
from core.data_cache import read_revision

START = date(2026, 1, 1)
SOURCES = ("operational", "commercial", "azure", "clockify")
PLACEHOLDERS = {"", "tbd", "(no value)", "no value", "viaticos", "viáticos"}


def pid_key(value):
    """Case-insensitive exact ID; retain every S#/CR# suffix."""
    return str(value or "").strip().casefold()


def identity():
    """A new source generation or reporting cut invalidates only this view."""
    values = {
        "schema": 4,
        "revision": read_revision(),
        "through": source_date().isoformat(),
        "cutoff": configured_cutoff(),
        "sources": list(
            SourceSnapshot.objects.order_by("name").values_list(
                "name", "revision", "error"
            )
        ),
        "rates": list(
            AnnualRateSchedule.objects.order_by("year", "revision").values_list(
                "year", "revision"
            )
        ),
        "azure": EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .values_list("pk", flat=True)
        .first(),
        "commercial_current": commercial.status()["available"],
    }
    digest = hashlib.sha256(
        json.dumps(
            values, ensure_ascii=False, default=str, separators=(",", ":")
        ).encode()
    ).hexdigest()
    return digest, values


def compare(budget, observed, complete):
    """An unknown total never becomes a confirmed zero or remaining balance."""
    if budget is None or observed is None:
        return {"percent": None, "remaining": None, "overrun": None}
    b, h = Decimal(str(budget)), Decimal(str(observed))
    return {
        "percent": float(h / b * 100) if complete and b > 0 else None,
        "remaining": float(b - h) if complete else None,
        "overrun": float(max(h - b, Decimal(0))) if complete else None,
    }


def rollup(rows):
    """Deduplicate entry IDs; do not add conflicting or overlapping budgets."""
    candidates = [r for r in rows if r.get("budget") is not None]
    ids = {pid_key(r["id"]) for r in candidates}
    overlap = set()
    seen = set()
    for row in candidates:
        identifier = pid_key(row["id"])
        if identifier in seen:
            overlap.add(identifier)
        seen.add(identifier)
    for pid in ids:
        base = re.sub(r"_(?:S\d+|CR\d*(?:_S\d+)?)$", "", pid, flags=re.I)
        if base != pid and base in ids:
            overlap.update((pid, base))
    eligible = [r for r in candidates if pid_key(r["id"]) not in overlap]
    budget = (
        sum((Decimal(str(r["budget"])) for r in eligible), Decimal(0))
        if eligible
        else None
    )
    ledger = {}
    conflicts = set()
    for row in eligible:
        for entry in row.get("ledger", []):
            value = (entry.get("hours"), entry.get("cost"))
            identifier = entry["entry_id"]
            if identifier in ledger and ledger[identifier] != value:
                conflicts.add(identifier)
            ledger[identifier] = value
    usable = [
        value
        for identifier, value in ledger.items()
        if identifier not in conflicts
    ]
    known_empty = bool(eligible) and all(
        r.get("hours_complete") for r in eligible
    )
    hours = (
        sum((Decimal(str(h)) for h, _ in usable), Decimal(0))
        if usable or (known_empty and not ledger)
        else None
    )
    costs = [Decimal(str(c)) for _, c in usable if c is not None]
    cost = (
        sum(costs, Decimal(0))
        if costs or (known_empty and not ledger)
        else None
    )
    complete = (
        bool(eligible)
        and not overlap
        and not conflicts
        and all(r.get("hours_complete") for r in eligible)
        and len(candidates) == len(rows)
    )
    return {
        "budget": float(budget) if budget is not None else None,
        "hours": float(hours) if hours is not None else None,
        "cost": float(cost) if cost is not None else None,
        "hours_complete": complete,
        "cost_complete": complete
        and all(r.get("cost_complete") for r in eligible),
        "budget_projects": len(eligible),
        "projects": len(rows),
        "entries": len(ledger) - len(conflicts),
        "entry_conflicts": len(conflicts),
        "overlap_ids": sorted(overlap),
        **compare(budget, hours, complete),
    }


def prepare(progress=lambda text: None):
    """Prepare local selection, historical HR rates and source ID checks."""
    signature, inputs = identity()
    if ControlSnapshot.objects.filter(pk=signature).exists():
        return ControlSnapshot.objects.get(pk=signature)
    cutoff = date.fromisoformat(inputs["through"])
    records = {}
    issues = []
    aliases = {
        alias.key: alias.client.name
        for alias in ClientAlias.objects.select_related("client")
    }

    def record(account, pid):
        account = aliases.get(operational_estimates.key(account), account)
        key = (operational_estimates.key(account), pid_key(pid))
        if not key[0] or key[1] in PLACEHOLDERS:
            return None
        return records.setdefault(
            key,
            {
                "account": account,
                "id": pid,
                "sources": dict.fromkeys(SOURCES, False),
                "budget": None,
                "hours": None,
                "cost": None,
                "ledger": [],
                "hours_complete": False,
                "cost_complete": False,
                "issues": [],
                "origins": [],
                "azure_scopes": [],
            },
        )

    def issue(row, code, message, owner, source, origin=None):
        item = {
            "code": code,
            "message": message,
            "owner": owner,
            "source": source,
            "account": row["account"],
            "id": row["id"],
            "rows": origin or [],
        }
        if not any(
            i["code"] == code and i["source"] == source for i in row["issues"]
        ):
            row["issues"].append(item)

    op = operational_estimates.status()
    if op["available"]:
        entries = OperationalEstimateRow.objects.filter(
            observation__source_id=operational_estimates.NAME,
            observation__revision=op["revision"],
            in_scope=True,
        ).order_by("source_row")
        for entry in entries:
            row = record(entry.account, entry.project_id)
            if row is None:
                continue
            row["sources"]["operational"] = True
            row["origins"].append(
                {
                    "source": "Estimacion_operativa",
                    "row": entry.source_row,
                    "revision": op["revision"],
                }
            )
            row["plan_start"] = entry.values.get("plan_start")
            row["name"] = entry.values.get("name")
            row["budget"] = entry.values.get("budget_hours")
            if any(i["reason"] == "duplicate_project" for i in entry.issues):
                row["budget"] = None
                issue(
                    row,
                    "duplicate_budget",
                    "Confirmar la fila oficial del presupuesto.",
                    "Brandon / DM",
                    "Estimacion_operativa",
                )
            for problem in entry.issues:
                if problem["reason"] != "duplicate_project":
                    issue(
                        row,
                        "operational_field_" + problem["field"],
                        "Revisar "
                        + problem["field"]
                        + " en la fila de origen.",
                        "DM",
                        "Estimacion_operativa",
                        [entry.source_row],
                    )
    comm = commercial.status()
    if comm["available"]:
        entries = CommercialRow.objects.filter(
            observation__source_id=commercial.NAME,
            observation__revision=comm["revision"],
            in_scope=True,
        )
        for entry in entries:
            row = record(entry.account, entry.project_id)
            if row is None:
                row = {
                    "account": entry.account,
                    "id": entry.project_id or "Sin Project ID",
                }
                issues.append(
                    {
                        **row,
                        "code": "unassigned_commercial",
                        "message": "Asignar Project ID al registro comercial.",
                        "owner": "Flor / Comercial",
                        "source": "DataRevenue",
                        "rows": [entry.source_row],
                    }
                )
                continue
            row["sources"]["commercial"] = True
            if entry.issues:
                issue(
                    row,
                    "commercial_fields",
                    "Revisar datos comerciales en origen.",
                    "Flor / Comercial",
                    "DataRevenue",
                    [entry.source_row],
                )
    run = inputs["azure"]
    if run:
        for source in EvaAzureSource.objects.filter(extraction_id=run):
            scopes = list(
                EvaScopeSnapshot.objects.filter(source=source).values_list(
                    "row", flat=True
                )
            )
            for candidate in scopes:
                fields = candidate.get("fields") or {}
                account = fields.get("client", "")
                account = aliases.get(
                    operational_estimates.key(account), account
                )
                last = candidate.get("finish") or candidate.get(
                    "iteration_finish"
                )
                if last and last < START.isoformat():
                    continue
                for pid in {source.name, candidate.get("project_id", "")}:
                    row = (
                        record(account, pid)
                        if pid == source.name
                        else records.get(
                            (operational_estimates.key(account), pid_key(pid))
                        )
                    )
                    if row is not None:
                        row["sources"]["azure"] = True
                        scope_id = candidate.get("project_id")
                        if scope_id and scope_id not in row["azure_scopes"]:
                            row["azure_scopes"].append(scope_id)
    clock_ids = set()
    for name in (
        ClockifyTimeEntry.objects.filter(
            entry_date__gte=START, entry_date__lte=cutoff
        )
        .values_list("project_name", flat=True)
        .distinct()
    ):
        if match := BUSINESS_ID.search(name.upper()):
            clock_ids.add(pid_key(match[0]))
    known_ids = {pid_key(r["id"]) for r in records.values()}
    for pid in sorted(clock_ids - known_ids):
        issues.append(
            {
                "account": "",
                "id": pid.upper(),
                "code": "clockify_account_pending",
                "message": "Clockify: confirmar cuenta e ID de negocio.",
                "owner": "DM",
                "source": "Clockify",
                "rows": [],
            }
        )
    resolver = WorkforceRates()
    months = set(ClockifyMonthSync.objects.values_list("month", flat=True))
    required = {
        date(y, m, 1)
        for y in range(START.year, cutoff.year + 1)
        for m in range(1, 13)
        if START <= date(y, m, 1) <= cutoff
    }
    for index, row in enumerate(records.values(), 1):
        row["sources"]["clockify"] = pid_key(row["id"]) in clock_ids
        if not row["sources"]["operational"]:
            issue(
                row,
                "budget_missing",
                "Falta presupuesto para este ID exacto.",
                "DM",
                "Estimacion_operativa",
            )
        elif not row["sources"]["commercial"]:
            issue(
                row,
                "commercial_link",
                "Falta vincular este ID con DataRevenue.",
                "Flor / Comercial",
                "DataRevenue",
            )
        if row["budget"] is None:
            continue
        progress(f"{index}/{len(records)}: {row['id']}")
        with applied(ExecutivePeriod(START, cutoff, "rango")):
            saved, error = project_evidence(row["id"], row["account"])
            detail = estimate_project(saved, START, cutoff, resolver=resolver)
        row["hours"] = detail.get("hours")
        row["cost"] = detail.get("cost")
        row["ledger"] = detail.get("entries", [])
        row["sources"]["clockify"] |= bool(
            saved and saved.get("entry_metadata_version", 0) >= 2
        )
        historical = (
            not row.get("plan_start") or row["plan_start"] < START.isoformat()
        )
        row["hours_complete"] = bool(
            detail.get("available")
            and not detail.get("allocation_pending")
            and not historical
            and required <= months
            and not any(
                e.get("reason") == "local_entry_pending" for e in row["ledger"]
            )
        )
        row["cost_complete"] = row["hours_complete"] and detail.get(
            "complete", False
        )
        row.update(compare(row["budget"], row["hours"], row["hours_complete"]))
        if row.get("overrun"):
            issue(
                row,
                "hours_overrun",
                "El consumo registrado supera el presupuesto vigente. "
                "Revisar alcance y horas.",
                "DM",
                "Clockify / Presupuesto",
            )
        if error or not row["hours_complete"]:
            issue(
                row,
                "hours_partial",
                error or "Revisar cobertura, fechas y asignación de horas.",
                "DM",
                "Clockify",
            )
        if detail.get("missing_hours") or detail.get("source", {}).get("error"):
            reasons = {
                e["reason"]
                for e in row["ledger"]
                if e.get("reason") and e["reason"] != "local_entry_pending"
            }
            annual_only = reasons == {"annual_rate_pending"}
            historical_only = (
                bool(reasons) and "annual_rate_pending" not in reasons
            )
            explanation = "; ".join(REASONS.get(r, r) for r in sorted(reasons))
            issue(
                row,
                "rates_partial",
                explanation or "Revisar disponibilidad de Planilla y tarifas.",
                "Flor"
                if annual_only
                else "Cinthya"
                if historical_only
                else "Flor / Cinthya",
                "Master rates"
                if annual_only
                else "Planilla Máster"
                if historical_only
                else "Planilla / Master rates",
            )
    if identity()[0] != signature:
        raise ValueError(
            "Las fuentes cambiaron durante el control; vuelve a preparar."
        )
    with transaction.atomic():
        return ControlSnapshot.objects.get_or_create(
            signature=signature,
            defaults={
                "inputs": inputs,
                "rows": list(records.values()),
                "issues": issues,
            },
        )[0]


def report(scope, account="", project=""):
    """Read one prepared control with account filtering before deduplication."""
    signature, inputs = identity()
    snapshot = ControlSnapshot.objects.filter(pk=signature).first()
    if not snapshot or identity()[0] != signature:
        return {
            "available": False,
            "rows": [],
            "issues": [],
            "totals": {},
            "through": inputs["through"],
            "error": "Control de fuentes pendiente de preparar.",
        }

    def allowed(row):
        return (
            scope.allows_account(row["account"])
            and (
                not account
                or operational_estimates.same_account(row["account"], account)
            )
            and (not project or pid_key(row["id"]) == pid_key(project))
        )

    rows = [r for r in snapshot.rows if allowed(r)]
    issues = [i for r in rows for i in r["issues"]] + [
        i for i in snapshot.issues if allowed(i)
    ]
    totals = rollup(rows)
    for identifier in totals["overlap_ids"]:
        row = next(r for r in rows if pid_key(r["id"]) == identifier)
        issues.append(
            {
                "id": row["id"],
                "account": row["account"],
                "code": "budget_overlap",
                "source": "Presupuesto",
                "message": (
                    "Confirmar si el alcance del padre incluye al bloque. "
                    "No se suman ambos presupuestos."
                ),
                "owner": "DM",
                "rows": [],
            }
        )
    if totals["entry_conflicts"]:
        issues.append(
            {
                "id": "",
                "account": account,
                "code": "entry_conflict",
                "source": "Clockify",
                "message": (
                    f"{totals['entry_conflicts']} registros compartidos tienen "
                    "cantidades distintas. Revisar asignación."
                ),
                "owner": "DM",
                "rows": [],
            }
        )
    issues.sort(
        key=lambda i: (
            i["code"]
            not in {"hours_overrun", "duplicate_budget", "entry_conflict"},
            i.get("id", ""),
        )
    )
    accounts = defaultdict(list)
    for row in rows:
        accounts[row["account"]].append(row)
    return {
        "available": True,
        "through": inputs["through"],
        "prepared_at": snapshot.prepared_at.isoformat(),
        "rows": [{k: v for k, v in r.items() if k != "ledger"} for r in rows],
        "issues": issues,
        "totals": totals,
        "accounts": [
            {"name": name, **rollup(group)} for name, group in accounts.items()
        ],
    }

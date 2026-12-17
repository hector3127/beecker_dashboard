"""Read-only project visibility for the 2026+ profitability module."""

from collections import defaultdict

from django.db.models import Max

from apps.datastore.models import (
    ClientAlias,
    ClockifyTimeEntry,
    Project,
    SheetSnapshot,
)
from apps.portal.services.eva_azure_source import BUSINESS_ID
from apps.portal.services.financial_azure_dates import azure_scopes
from apps.portal.services.revenue import REVENUE_STATUSES
from apps.profitability.models import OperationalEstimateRow
from apps.profitability.operational_estimates import (
    NAME,
    key,
    parse_day,
    status,
)
from apps.profitability.workforce import START


def catalog(scope):
    """Keep dated activity, legacy-only projects and missing dates distinct.

    This is a navigation catalogue, never an input to financial calculations.
    Dates before 2026 do not exclude a project with later hours or revenue.
    SOW links are not inferred from client or project names.
    """
    aliases = {
        alias.key: alias.client.name
        for alias in ClientAlias.objects.select_related("client")
    }
    snapshots = {
        s.name: s.rows
        for s in SheetSnapshot.objects.filter(name__in=("DataRevenue", "MPB"))
    }
    financial_owners = defaultdict(set)
    for raw in snapshots.get("DataRevenue", [])[1:]:
        if len(raw) > 4 and raw[1] and raw[4]:
            financial_owners[str(raw[4]).strip().casefold()].add(
                str(raw[1]).strip()
            )
    accounts, records = {}, {}
    all_owners = defaultdict(set)

    def record(account, pid, name="", service=""):
        pid = str(pid or "").strip()
        owners = financial_owners.get(pid.casefold(), set())
        if len(owners) == 1:
            account = next(iter(owners))
        account = aliases.get(key(account), str(account or "").strip())
        if account and pid:
            all_owners[pid.casefold()].add(key(account))
        if not account or not scope.allows_account(account):
            return None
        owner = accounts.setdefault(
            key(account), {"name": account, "active": False}
        )
        if (
            key(pid) in {"", "tbd", "no value", "(no value)", "viaticos"}
            or len(list(BUSINESS_ID.finditer(pid))) > 1
        ):
            return owner
        row = records.setdefault(
            (key(account), pid.casefold()),
            {
                "id": pid,
                "account": account,
                "name": "",
                "service": "",
                "evidence": set(),
                "dated_before": False,
                "date_pending": False,
            },
        )
        row["name"] = row["name"] or str(name or "")
        row["service"] = row["service"] or str(service or "")
        return row

    def activity(row, source):
        if row is not None:
            if "evidence" in row:
                row["evidence"].add(source)
                accounts[key(row["account"])]["active"] = True
            else:
                row["active"] = True

    def dates(row, first, last, source):
        if row is None or "evidence" not in row:
            return
        if not first and not last:
            return
        start, end = parse_day(first), parse_day(last)
        if (
            (first and not start)
            or (last and not end)
            or (start and end and start > end)
        ):
            row["date_pending"] = True
        elif (end and end >= START) or (start and start >= START):
            activity(row, source)
        elif end and end < START:
            row["dated_before"] = True
        else:
            row["date_pending"] = True

    # Existing exact ownership is useful even when the project has no dates.
    for p in Project.objects.exclude(client=None).select_related("client"):
        record(p.client.name, p.internal_id, p.name, p.service)

    for raw in snapshots.get("DataRevenue", [])[1:]:
        if len(raw) < 8:
            continue
        row = record(raw[1], raw[4])
        day = parse_day(raw[6])
        if str(raw[0]).strip().casefold() in REVENUE_STATUSES:
            if day and day >= START:
                activity(row, "DataRevenue")
            elif day and row is not None and "evidence" in row:
                row["dated_before"] = True
            elif row is not None and "evidence" in row:
                row["date_pending"] = True

    rows = snapshots.get("MPB", [])
    if rows:
        headers = [str(h).strip().upper() for h in rows[0]]
        if all(
            headers.count(h) == 1 for h in ("ID", "CLIENTE", "INICIO", "FIN")
        ):
            columns = [
                headers.index(h) for h in ("ID", "CLIENTE", "INICIO", "FIN")
            ]
            for raw in rows[1:]:
                if len(raw) <= max(columns):
                    continue
                pid, account, start, end = [raw[i] for i in columns]
                dates(record(account, pid), start, end, "MPB")

    op = status()
    if op["available"]:
        for item in OperationalEstimateRow.objects.filter(
            observation__source_id=NAME, observation__revision=op["revision"]
        ):
            v = item.values
            row = record(
                item.account, item.project_id, v.get("name"), v.get("service")
            )
            dates(row, v.get("plan_start"), v.get("plan_finish"), NAME)
            dates(row, v.get("actual_start"), v.get("actual_finish"), NAME)

    for item in azure_scopes():
        fields = item.get("fields") or {}
        row = record(
            fields.get("client"),
            item.get("project_id"),
            fields.get("project_name"),
            fields.get("service"),
        )
        dates(
            row,
            item.get("start") or item.get("iteration_start"),
            item.get("finish") or item.get("iteration_finish"),
            "Azure",
        )

    owners = defaultdict(set)
    for account_key, pid in records:
        owners[pid].add(account_key)
    for entry in (
        ClockifyTimeEntry.objects.filter(
            entry_date__gte=START, duration_seconds__gt=0
        )
        .values("project_name")
        .annotate(last=Max("entry_date"))
    ):
        identifiers = {
            m[0].casefold()
            for m in BUSINESS_ID.finditer(entry["project_name"] or "")
        }
        if len(identifiers) != 1:
            continue
        pid = next(iter(identifiers))
        if len(owners[pid]) == 1 and len(all_owners[pid]) == 1:
            activity(records[(next(iter(owners[pid])), pid)], "Clockify")

    result = []
    for account_key, account in sorted(accounts.items()):
        projects, pending = [], []
        for (owner, _), row in records.items():
            if owner != account_key:
                continue
            if row["evidence"]:
                state = "eligible"
            elif row["dated_before"] and not row["date_pending"]:
                continue
            else:
                state = "pending"
            item = {k: row[k] for k in ("id", "name", "service")}
            item.update(state=state, evidence=sorted(row["evidence"]))
            (projects if state == "eligible" else pending).append(item)
        if account["active"] or projects or pending:
            result.append(
                {
                    **account,
                    "aliases": [
                        alias
                        for alias, name in aliases.items()
                        if key(name) == account_key
                    ],
                    "projects": projects,
                    "pending_projects": pending,
                }
            )
    return {
        "from": START.isoformat(),
        "available": bool(
            records or any(len(rows) > 1 for rows in snapshots.values())
        ),
        "accounts": result,
    }

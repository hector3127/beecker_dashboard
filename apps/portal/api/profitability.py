"""Existing financial account evidence, with the usual capability and scope."""

from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.checks import capability_permission, scope_for
from apps.portal.api.screens import requested_period
from apps.portal.services.account_profitability import (
    load_account_profitability,
)
from apps.portal.services.executive_period import applied, bounds
from apps.portal.services.finance_review import presentation
from apps.portal.services.financial_cache import cached_financial_snapshot
from core.utils.dates import to_datetime
from core.utils.text import normalize_name


def project_dates(scope):
    """Read exact MPB dates; do not infer dates from parent projects."""
    from apps.datastore.models import SheetSnapshot

    saved = SheetSnapshot.objects.filter(name="MPB").first()
    if not saved or not saved.rows:
        return {}
    headers = [str(value).strip().upper() for value in saved.rows[0]]
    if any(
        headers.count(name) != 1 for name in ("ID", "CLIENTE", "INICIO", "FIN")
    ):
        return {}
    columns = [
        headers.index(name) for name in ("ID", "CLIENTE", "INICIO", "FIN")
    ]
    candidates = {}
    for row in saved.rows[1:]:
        if len(row) <= max(columns):
            continue
        pid, account, start, end = [row[index] for index in columns]
        if not pid or not scope.allows_account(account):
            continue
        first, last = to_datetime(start), to_datetime(end)
        pair = (
            first.date().isoformat() if first else None,
            last.date().isoformat() if last else None,
        )
        candidates.setdefault(str(pid).strip().casefold(), set()).add(
            (normalize_name(account), *pair)
        )
    return {
        pid: {
            "account": next(iter(values))[0],
            "start": next(iter(values))[1],
            "end": next(iter(values))[2],
        }
        for pid, values in candidates.items()
        if len(values) == 1
    }


class ProfitabilityPortfolioView(APIView):
    """Read the current account report without adding financial calculations."""

    permission_classes = [
        *APIView.permission_classes,
        capability_permission("view_costs"),
    ]

    def get(self, request):
        """Public authorized accounts and scoped company totals."""
        scope = scope_for(request)
        with applied(requested_period(request)):
            rows = load_account_profitability().get("accounts", [])
            rows = [row for row in rows if scope.allows_account(row["name"])]
            snapshot = cached_financial_snapshot()
            first, last = bounds()
            from apps.portal.services.financial_groups import (
                available,
                grouped_rows,
            )

            groups = available(scope)
            if groups:
                rows = grouped_rows(rows, groups)
        keys = (
            "name",
            "projects",
            "revenue",
            "cost",
            "gross_profit",
            "margin",
            "pending",
            "investment_cost",
            "invoiced",
            "collected",
            "collections_percent",
            "classification",
            "url",
            "is_group",
            "id",
        )

        def public(row):
            result = {key: row.get(key) for key in keys}
            if row.get("pending") and row.get("cost") == 0:
                result.update(cost=None, gross_profit=None, margin=None)
                if row.get("investment_cost") == 0:
                    result["investment_cost"] = None
            if row.get("is_group"):
                result["rows"] = [
                    public(child) for child in row.get("rows", [])
                ]
            return result

        accounts = [public(row) for row in rows]
        totals = (
            {
                "revenue": snapshot.get("revenue"),
                "costs": snapshot.get("costs"),
            }
            if scope.unrestricted
            else {}
        )
        if scope.unrestricted and not totals.get("revenue"):
            from apps.portal.services.revenue import load_revenue
            from apps.portal.services.revenue_costs import cost_summary

            with applied(requested_period(request)):
                totals["revenue"] = load_revenue()
                totals["costs"] = cost_summary()
        return Response(
            {
                "data": {
                    "accounts": accounts,
                    "totals": presentation(request, totals),
                    "project_dates": project_dates(scope),
                },
                "meta": {
                    "start": first.isoformat(),
                    "end": last.isoformat(),
                    "loaded_at": snapshot.get("loaded_at"),
                },
            }
        )

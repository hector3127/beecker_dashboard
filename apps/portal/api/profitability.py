"""Existing financial account evidence, with the usual capability and scope."""

from rest_framework.exceptions import NotFound, ParseError, PermissionDenied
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
from apps.profitability.commercial import reference as commercial_reference
from apps.profitability.commercial import status as commercial_status
from apps.profitability.operational_estimates import (
    account_estimates,
)
from apps.profitability.operational_estimates import (
    status as operational_status,
)
from apps.profitability.project_catalog import catalog as project_catalog
from apps.profitability.sources import catalog
from apps.profitability.workforce import START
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
        period = requested_period(request)
        if period and period.start < START:
            raise ParseError("Rentabilidad de cuentas inicia en 2026.")
        with applied(period):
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
                    "project_catalog": project_catalog(scope),
                    "client_catalog": catalog(scope),
                    "clockify_from": clockify_from(),
                    "revenue_from": revenue_from(),
                    "workforce_source": workforce_status(),
                    "operational_source": operational_status(),
                    "commercial_source": commercial_status(),
                },
                "meta": {
                    "start": first.isoformat(),
                    "end": last.isoformat(),
                    "loaded_at": snapshot.get("loaded_at"),
                },
            }
        )


def clockify_from():
    """First month stored locally; costs cannot be read before it."""
    from apps.datastore.models import ClockifyMonthSync

    first = ClockifyMonthSync.objects.order_by("month").first()
    return max(first.month, START).isoformat() if first else None


def workforce_status():
    """Publish source availability without disclosing HR identities."""
    from apps.profitability.workforce_rates import WorkforceRates

    return WorkforceRates(load_people=False).metadata()


class ProfitabilityOperationalEstimatesView(APIView):
    """Read only the independent account's imported operational source."""

    permission_classes = ProfitabilityPortfolioView.permission_classes

    def get(self, request):
        """Expose account-scoped rows with their independent revision."""
        account = request.query_params.get("nombre", "").strip()
        pid = request.query_params.get("id", "").strip()
        if not account:
            raise ParseError("Falta cuenta.")
        if not scope_for(request).allows_account(account):
            raise PermissionDenied("No tienes acceso a esta cuenta.")
        result = account_estimates(account, pid)
        return Response(
            {
                "data": result,
                "meta": {"from": START.isoformat(), "scope": "project_total"},
            }
        )


class ProfitabilityCommercialView(APIView):
    """Read only the permitted account's exact commercial source evidence."""

    permission_classes = ProfitabilityPortfolioView.permission_classes

    def get(self, request):
        """Never turn monthly recognized revenue into a sold price."""
        account = request.query_params.get("nombre", "").strip()
        if not account:
            raise ParseError("Falta cuenta.")
        if not scope_for(request).allows_account(account):
            raise PermissionDenied("No tienes acceso a esta cuenta.")
        result = commercial_reference(
            account, request.query_params.get("id", "").strip()
        )
        return Response({"data": result, "meta": {"from": START.isoformat()}})


class ProfitabilityControlView(APIView):
    """Read prepared comparisons and review tasks within the allowed scope."""

    permission_classes = ProfitabilityPortfolioView.permission_classes

    def get(self, request):
        """Filter account and project before consolidating unique records."""
        from apps.profitability.controls import report

        scope = scope_for(request)
        account = request.query_params.get("nombre", "").strip()
        if account and not scope.allows_account(account):
            raise PermissionDenied("No tienes acceso a esta cuenta.")
        return Response(
            {
                "data": report(
                    scope, account, request.query_params.get("id", "").strip()
                ),
                "meta": {},
            }
        )


class ProfitabilityProjectWorkforceView(APIView):
    """An independent estimate for one authorized account and project."""

    permission_classes = ProfitabilityPortfolioView.permission_classes

    def get(self, request):
        """Read persisted entry allocation, HR history and annual rates only."""
        from apps.portal.services.financial_sources import financial_reader
        from apps.portal.services.revenue_costs import project_ids
        from apps.profitability.models import SourceSnapshot
        from apps.profitability.workforce_costs import (
            estimate_project,
            project_evidence,
        )
        from core.data_cache import read_revision

        account = request.query_params.get("nombre", "").strip()
        pid = request.query_params.get("id", "").strip()
        if not account or not pid:
            raise ParseError("Falta cuenta o Project ID.")
        if not scope_for(request).allows_account(account):
            raise PermissionDenied("No tienes acceso a esta cuenta.")
        with applied(requested_period(request)):
            revision = read_revision()
            first, last = bounds()
            if first < START:
                raise ParseError("La estimación por Planilla inicia en 2026.")
            allowed = {
                value.casefold(): value
                for value in project_ids(financial_reader(), account)
            }
            own_revision = None
            if pid.casefold() not in allowed:
                own_revision = list(
                    SourceSnapshot.objects.order_by("name").values_list(
                        "name", "revision", "error"
                    )
                )
                own = account_estimates(account, pid)
                reference = commercial_reference(account, pid)
                if (own.get("available") and own.get("projects")) or (
                    reference.get("available")
                    and reference.get("opportunities")
                ):
                    allowed[pid.casefold()] = pid
            if pid.casefold() not in allowed:
                raise NotFound("El proyecto no pertenece a esta cuenta.")
            saved, error = project_evidence(allowed[pid.casefold()], account)
            result = estimate_project(saved, first, last)
            if error:
                result.update(preparing=False, error=error)
            latest = workforce_status()
            used = result.get("source", {})
            if (
                read_revision() != revision
                or latest.get("revision") != used.get("revision")
                or latest.get("rate_revisions") != used.get("rate_revisions")
                or (
                    own_revision is not None
                    and own_revision
                    != list(
                        SourceSnapshot.objects.order_by("name").values_list(
                            "name", "revision", "error"
                        )
                    )
                )
            ):
                result.update(
                    available=False,
                    complete=False,
                    cost=None,
                    hours=None,
                    people=[],
                    entries=[],
                    preparing=False,
                    error="Las fuentes cambiaron; vuelve a consultar.",
                )
        return Response(
            {
                "data": result,
                "meta": {"start": first.isoformat(), "end": last.isoformat()},
            }
        )


def revenue_from():
    """First DataRevenue date that counts as revenue; margins start there."""
    from apps.datastore.models import SheetSnapshot
    from apps.portal.services.revenue import REVENUE_STATUSES

    saved = SheetSnapshot.objects.filter(name="DataRevenue").first()
    days = [
        day
        for row in (saved.rows[1:] if saved and saved.rows else [])
        if len(row) > 7
        and str(row[0]).strip().casefold() in REVENUE_STATUSES
        and (day := to_datetime(row[6]))
    ]
    return min(days).date().isoformat() if days else None

"""Read-only monthly financial history for an authorized account."""

from rest_framework.exceptions import ParseError
from rest_framework.request import Request
from rest_framework.response import Response

from apps.portal.api.account import AccountFinanceView, _client
from apps.portal.services.account_financial_history import (
    load_account_financial_history,
)
from apps.portal.services.account_financial_period import account_period
from apps.portal.services.executive_period import applied


class AccountFinancialHistoryView(AccountFinanceView):
    """Annual 2026 account history, without DM management allocation."""

    def get(self, request: Request) -> Response:
        """Return prepared monetary evidence and explicit pending amounts."""
        client = _client(request)
        try:
            period = account_period(request.query_params)
        except (ValueError, TypeError, OverflowError) as error:
            raise ParseError(str(error)) from error
        with applied(period):
            data = load_account_financial_history(client)
        return Response(
            {
                "data": data,
                "meta": {
                    "year": period.start.year
                    if period.start.year == period.end.year
                    else None,
                    "dm_included": False,
                },
            }
        )

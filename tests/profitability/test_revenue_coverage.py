"""Margins start where DataRevenue has revenue, not where Clockify starts."""

import pytest
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.portal.api.profitability import revenue_from

pytestmark = pytest.mark.django_db
HEADER = ["Status", "Cliente", "Opp", "Service", "ID", "Horas", "Fecha", "USD"]


def test_first_counted_revenue_date():
    SheetSnapshot.objects.create(
        name="DataRevenue",
        synced_at=timezone.now(),
        rows=[
            HEADER,
            ["", "Acme", "", "", "A1", "", "2025-03-01", 10],
            ["Collected", "Acme", "", "", "A1", "", "2026-01-15", 10],
            ["Confirmed", "Acme", "", "", "A1", "", "2026-01-02", 10],
        ],
    )
    # Blank status rows are not revenue, even if older.
    assert revenue_from() == "2026-01-02"


def test_without_revenue_there_is_no_start():
    assert revenue_from() is None

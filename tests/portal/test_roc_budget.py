from datetime import date

import pytest

from apps.portal.models import RocMonthlyBudget
from apps.portal.services.roc_summary import build_summary


@pytest.mark.django_db
def test_confirmed_budget_keeps_total_and_service_difference(monkeypatch):
    RocMonthlyBudget.objects.update_or_create(
        month=date(2026, 10, 1),
        defaults={
            "total_hours": 2578,
            "services": {"SaaS": 791, "AER ROC": 88, "ROC": 978, "RaaS": 633},
            "source": "Confirmado por Héctor",
        },
    )
    monkeypatch.setattr(
        "apps.portal.services.roc_summary.monthly_summary",
        lambda key: {
            "capacity": 2800,
            "actual": 1000,
            "working_days": 22,
            "hours_per_day": 8,
            "services": {},
            "consumption": None,
            "resources": 16,
            "cut": "2026-10-31",
            "partial": False,
        },
    )
    result = build_summary("2026-10", {})
    row = next(r for r in result["months"] if r["month"] == "2026-10")
    assert row["committed"] == 2578
    assert row["service_budgets"]["ROC"] == 978
    assert row["budget_difference"] == 88
    assert row["capacity"] == 2800

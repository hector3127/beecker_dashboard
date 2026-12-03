"""Finance's agreed criteria, review permissions and record conservation."""

import copy
from datetime import date

import pytest
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.portal.models import (
    FinancialAccountGroup,
    FinancialAccountMember,
    FinancialReview,
)
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.finance_review import presentation
from apps.portal.services.financial_groups import available, consolidate

pytestmark = pytest.mark.django_db


@pytest.fixture
def report(monkeypatch):
    data = {
        "opportunities": [
            {
                "account": "Acme",
                "name": "OP",
                "projects": [
                    {
                        "id": "P1",
                        "cost": 10,
                        "hours": 1,
                        "issues": ["Bolsa sin revenue propio"],
                    }
                ],
            }
        ]
    }
    monkeypatch.setattr(
        "apps.portal.api.finance_review.load_margins",
        lambda *args: copy.deepcopy(data),
    )
    return data


def test_notes_require_finance_capability(client, enforced, report):
    enforced("direction", caps=frozenset({"view_costs"}))
    response = client.get(
        "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P1"
    )
    assert response.status_code == 403
    assert FinancialReview.objects.count() == 0


def test_review_available_locally_when_access_is_disabled(
    client, settings, report
):
    settings.ACCESS_ENFORCED = False
    url = "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P1"
    assert client.get(url).status_code == 200
    response = client.post(
        url,
        {"status": "pending", "note": "Revisión local"},
        content_type="application/json",
    )
    assert response.status_code == 201
    assert FinancialReview.objects.get().actor == "local:access-not-enforced"
    from django.test import RequestFactory

    shown = presentation(
        RequestFactory().get("/"), {"issues": ["Tarifa pendiente"]}
    )
    assert shown["can_review"] is True
    assert shown["issues"] == ["Tarifa pendiente"]


def test_review_write_keeps_session_csrf_protection(client, enforced, report):
    from django.contrib.auth import get_user_model
    from django.test import Client

    enforced("finance", caps=frozenset({"view_costs", "review_finance"}))
    browser = Client(enforce_csrf_checks=True)
    browser.force_login(get_user_model().objects.get(username="finance"))
    response = browser.post(
        "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P1",
        {"status": "validated", "note": "Validado"},
        content_type="application/json",
    )
    assert response.status_code == 403
    assert FinancialReview.objects.count() == 0


def test_review_is_attributed_append_only_and_reopens_after_evidence_change(
    client, enforced, report
):
    enforced("finance", caps=frozenset({"view_costs", "review_finance"}))
    url = (
        "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P1"
        "&periodo=mes&anio=2026&mes=10"
    )
    before = copy.deepcopy(report)
    assert (
        client.post(
            url,
            {"status": "validated", "note": "Cubierto en contrato padre"},
            content_type="application/json",
        ).status_code
        == 201
    )
    current = client.get(url).json()["data"]["current"]
    assert current["status"] == "validated"
    assert current["actor"].startswith("user:")
    assert report == before
    assert FinancialReview.objects.get().start == date(2026, 10, 1)
    report["opportunities"][0]["projects"][0]["cost"] = 20
    response = client.get(url).json()["data"]
    assert response["current"] is None
    assert len(response["history"]) == 1
    assert (
        client.post(
            url,
            {"status": "pending", "note": "Revisar el nuevo consumo"},
            content_type="application/json",
        ).status_code
        == 201
    )
    assert FinancialReview.objects.count() == 2


def test_review_scope_and_project_membership_are_checked(
    client, enforced, report
):
    enforced(
        "limited",
        caps=frozenset({"view_costs", "review_finance"}),
        scope=AccessScope.limited(accounts=["Other"]),
    )
    assert (
        client.get(
            "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P1"
        ).status_code
        == 404
    )
    enforced("finance", caps=frozenset({"view_costs", "review_finance"}))
    assert (
        client.post(
            "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P2",
            {"status": "validated", "note": "x"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/finance/reviews/?nombre=Acme&oportunidad=OP&id=P1",
            {"status": "validated", "note": ""},
            content_type="application/json",
        ).status_code
        == 400
    )


def test_direction_redaction_keeps_partial_numbers_and_does_not_mutate_snapshot(
    client, enforced
):
    from django.contrib.auth import get_user_model
    from django.test import RequestFactory

    enforced("direction", caps=frozenset({"view_costs"}))
    request = RequestFactory().get("/")
    request.user = get_user_model().objects.get(username="direction")
    source = {
        "cost": 10,
        "complete": False,
        "projects": [
            {"issues": ["Internal diagnosis"], "cost": 10, "partial": True}
        ],
    }
    result = presentation(request, source)
    assert result["can_review"] is False
    assert result["complete"] is False and result["cost"] == 10
    assert result["projects"][0]["issues"] == []
    assert source["projects"][0]["issues"] == ["Internal diagnosis"]


def test_groups_deduplicate_cost_and_weight_margin_without_double_count(
    monkeypatch,
):
    monkeypatch.setattr(
        "apps.portal.services.opportunity_profitability.build_opportunities",
        lambda **kwargs: {
            "accounts": [
                {
                    "account": "A",
                    "period_revenue": 100,
                    "cost_partial": False,
                    "_entries": {"e1": 30},
                    "_ids": ["P1"],
                },
                {
                    "account": "B",
                    "period_revenue": 200,
                    "cost_partial": False,
                    "_entries": {"e1": 30},
                    "_ids": ["P1"],
                },
            ]
        },
    )
    group = {"name": "Group", "members": ["A", "B"]}
    rows = [{"name": "A", "revenue": 100}, {"name": "B", "revenue": 200}]
    result = consolidate(group, rows)
    assert result["cost"] == 30
    assert result["revenue"] == 300
    assert result["gross_profit"] == 270
    assert result["margin"] == 90


def test_group_requires_access_to_all_members():
    group = FinancialAccountGroup.objects.create(name="Group")
    FinancialAccountMember.objects.create(group=group, account="A")
    FinancialAccountMember.objects.create(group=group, account="Secret")
    assert available(AccessScope.limited(accounts=["A"])) == []
    assert len(available(AccessScope.everything())) == 1


def test_revenue_includes_confirmed_but_collections_keep_invoice_denominator(
    monkeypatch,
):
    from apps.portal.services import revenue
    from tests.fakes import InMemorySheetRepository

    source = InMemorySheetRepository(
        {
            "DataRevenue": [
                ["Status", "Account", "", "", "ID", "", "Date", "USD"],
                ["Collected", "A", "OP", "RaaS", "P1", "", "2026-10-01", 100],
                ["Invoiced", "A", "OP", "RaaS", "P1", "", "2026-10-02", 100],
                ["Confirmed", "A", "OP", "RaaS", "P1", "", "2026-10-03", 300],
            ]
        }
    )
    monkeypatch.setattr(revenue, "build_sheet_repository", lambda: source)
    monkeypatch.setattr(revenue.financial_results, "enabled", lambda: True)
    monkeypatch.setattr(revenue.financial_results, "read_snapshot", lambda: {})
    with applied(
        ExecutivePeriod(date(2026, 10, 1), date(2026, 10, 31), "rango")
    ):
        result = revenue.load_revenue()
    assert result["revenue"] == "500.00"
    assert result["invoiced"] == "200.00"
    assert result["collections_percent"] == 50


def test_manual_customer_alias_changes_reader_without_rewriting_source(
    settings,
):
    from apps.datastore.models import Client, ClientAlias, SheetSnapshot
    from apps.portal.services.financial_sources import LocalSheets

    settings.PROJECT_CAPTURES_DATABASE_ENABLED = False
    target = Client.objects.create(name="Nestle Mexico", key="nestle mexico")
    ClientAlias.objects.create(key="nestle mx", client=target, manual=True)
    raw = [["Status", "Account"], ["Confirmed", "Nestlé MX"]]
    SheetSnapshot.objects.create(
        name="DataRevenue", rows=raw, synced_at=timezone.now()
    )
    assert LocalSheets().read_values("DataRevenue")[1][1] == "Nestle Mexico"
    assert SheetSnapshot.objects.get(name="DataRevenue").rows == raw

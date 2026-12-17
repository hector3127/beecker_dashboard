"""The CRM extract cannot silently become an approved sales baseline."""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import Client, SheetSnapshot
from apps.portal.services import operational_results
from apps.profitability import commercial
from apps.profitability.models import (
    CommercialImport,
    CommercialRow,
    SourceSnapshot,
)
from core.data_cache import read_revision
from core.exceptions import DashboardError

pytestmark = pytest.mark.django_db
URL = "/api/v1/profitability/commercial/"
HEADERS = list(commercial.FIELDS)


def row(pid="P.001", opportunity="OP-1", **overrides):
    fields = dict(
        zip(
            HEADERS,
            [
                "Confirmed",
                "Acme",
                opportunity,
                "RaaS",
                pid,
                168,
                "01/01/2026",
                1000,
                0.65,
            ],
            strict=True,
        )
    )
    fields.update(overrides)
    return [fields[h] for h in HEADERS]


def source(*rows):
    return SheetSnapshot.objects.update_or_create(
        name="DataRevenue",
        defaults={
            "rows": [HEADERS, *rows],
            "row_count": len(rows) + 1,
            "synced_at": timezone.now(),
        },
    )[0]


def test_repeated_monthly_rows_never_multiply_sold_hours_or_create_sale_price():
    source(*[row() for _ in range(12)])
    commercial.capture()
    result = commercial.reference("Acme", "P.001")
    assert result["comparison"] == {
        "revenue": None,
        "hours": None,
        "cost": None,
        "margin": 65,
        "complete": False,
    }
    assert result["opportunities"][0]["reported_hours_values"] == [168]
    assert result["opportunities"][0]["row_count"] == 12
    assert result["opportunities"][0]["official_id"] is None
    assert CommercialRow.objects.count() == 12


def test_snapshots_keep_prior_versions_and_original_sources(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    with operational_results.preparation_scope() as draft:
        operational_results.stage(
            "facturability", {"month": "2026-12"}, {"ok": True}
        )
        operational_results.publish(draft, read_revision())
    original = source(row())
    revision = read_revision()
    commercial.capture()
    commercial.capture()
    assert CommercialImport.objects.count() == 1
    assert (
        SourceSnapshot.objects.get(pk=commercial.NAME).synced_at
        == original.synced_at
    )
    first_rows = original.rows
    source(row(**{"Gross Margin Comercial": 0.55}))
    commercial.capture()
    assert CommercialImport.objects.count() == 2
    assert CommercialImport.objects.get(revision=1).rows == first_rows
    assert commercial.reference("Acme", "P.001")["comparison"]["margin"] == 55
    assert read_revision() == revision
    assert operational_results.read("facturability", {"month": "2026-12"}) == {
        "ok": True
    }
    assert not Client.objects.exists()


def test_conflicting_margins_or_multiple_opportunities_are_not_averaged():
    source(row(), row(**{"Gross Margin Comercial": 0.7}))
    commercial.capture()
    assert commercial.reference("Acme", "P.001")["comparison"]["margin"] is None
    source(row(), row(opportunity="OP-2", **{"Gross Margin Comercial": 0.7}))
    commercial.capture()
    result = commercial.reference("Acme", "P.001")
    assert result["comparison"]["margin"] is None
    assert len(result["opportunities"]) == 2


@pytest.mark.parametrize("other", ["P.002", "", "TBD"])
def test_shared_opportunity_does_not_allocate_the_deal_to_one_project(
    other,
):
    source(row(), row(pid=other))
    commercial.capture()
    result = commercial.reference("Acme", "P.001")
    assert result["opportunities"][0]["reported_margin"] == 65
    assert result["comparison"]["margin"] is None


def test_negative_and_zero_margins_are_valid_while_out_of_range_stays_pending():
    source(row(**{"Gross Margin Comercial": 0, "Horas vendidas": 0}))
    commercial.capture()
    result = commercial.reference("Acme", "P.001")
    assert result["comparison"]["margin"] == 0
    assert result["opportunities"][0]["reported_hours_values"] == [0]
    source(row(**{"Gross Margin Comercial": -0.25}))
    commercial.capture()
    assert commercial.reference("Acme", "P.001")["comparison"]["margin"] == -25
    source(row(**{"Gross Margin Comercial": 1.259}))
    commercial.capture()
    result = commercial.reference("Acme", "P.001")
    assert result["comparison"]["margin"] is None
    assert (
        result["opportunities"][0]["rows"][0]["values"]["reported_margin"]
        == 125.9
    )


def test_blank_hours_and_source_errors_never_become_known_zero():
    source(row(**{"Horas vendidas": "", "Gross Margin Comercial": "#REF!"}))
    commercial.capture()
    result = commercial.reference("Acme", "P.001")
    assert result["comparison"]["margin"] is None
    assert result["opportunities"][0]["reported_hours_values"] == []
    assert any(
        i["reason"] == "source_error"
        for i in result["opportunities"][0]["rows"][0]["issues"]
    )


def test_old_dates_cancelled_records_and_unrelated_accounts_do_not_leak():
    source(
        row(),
        row("OLD", **{"Fecha Revenue Ajustado": "01/01/2025"}),
        row("CANCEL", **{"Status": "Cancelled"}),
        row("OTHER", **{"Cliente": "Beta"}),
    )
    commercial.capture()
    assert len(commercial.reference("Acme")["opportunities"]) == 1
    assert commercial.reference("Acme", "P.001_CR")["opportunities"] == []
    assert commercial.reference("Acme", "OTHER")["opportunities"] == []
    assert CommercialRow.objects.count() == 3


def test_invalid_source_is_retained_but_not_presented_as_a_fresh_comparison():
    original = source(row())
    commercial.capture()
    original.rows = [["#REF!"]]
    original.synced_at += timedelta(seconds=1)
    original.save()
    with pytest.raises(DashboardError):
        commercial.capture()
    assert CommercialImport.objects.count() == 1
    assert not commercial.reference("Acme", "P.001")["available"]
    with pytest.raises(CommandError):
        call_command("sync_profitability_commercial", stdout=StringIO())
    assert SourceSnapshot.objects.get(pk=commercial.NAME).error
    source(row())
    call_command("sync_profitability_commercial", stdout=StringIO())
    assert commercial.reference("Acme", "P.001")["available"]


def test_mixed_revisions_clear_the_entire_comparison(monkeypatch):
    source(row())
    commercial.capture()
    status = commercial.status
    count = 0

    def changed():
        nonlocal count
        count += 1
        result = status()
        if count == 2:
            result["revision"] += 1
        return result

    monkeypatch.setattr(commercial, "status", changed)
    result = commercial.reference("Acme", "P.001")
    assert not result["available"]
    assert result["comparison"]["margin"] is None
    assert result["opportunities"] == []


def test_api_requires_cost_permission_and_account_scope(client, enforced):
    source(row(), row("OTHER", **{"Cliente": "Beta"}))
    commercial.capture()
    enforced(
        "allowed",
        caps={"view_costs"},
        scope=AccessScope.limited(accounts=["Acme"]),
    )
    result = client.get(URL, {"nombre": "Acme", "id": "P.001"})
    assert result.status_code == 200
    assert result.json()["data"]["comparison"]["margin"] == 65
    assert client.get(URL, {"nombre": "Beta"}).status_code == 403
    assert client.get(URL).status_code == 400
    enforced("denied")
    assert client.get(URL, {"nombre": "Acme"}).status_code == 403


def test_failed_commercial_capture_does_not_skip_remaining_nightly_jobs(
    monkeypatch, settings
):
    from apps.portal.management.commands import sync_dashboard

    settings.PLANILLA_MASTER_SPREADSHEET_ID = ""
    calls = []

    def command(name, **kwargs):
        calls.append(name)
        if name == "sync_profitability_commercial":
            raise CommandError("Comercial pendiente")

    monkeypatch.setattr(sync_dashboard, "call_command", command)
    monkeypatch.setattr(
        sync_dashboard, "refresh", lambda *args: calls.append("prepare") or []
    )
    with pytest.raises(CommandError, match="Comercial pendiente"):
        call_command("sync_dashboard", stdout=StringIO())
    assert calls == [
        "sync_datastore",
        "sync_profitability_commercial",
        "sync_roc_clockify",
        "prepare",
        "prepare_profitability_control",
    ]

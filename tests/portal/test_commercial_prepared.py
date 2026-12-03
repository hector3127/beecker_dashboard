"""Commercial preparation keeps native rules, exact inputs and source errors."""

from datetime import UTC, datetime, timedelta
from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.portal.models import CommercialRateSnapshot, OperationalPreparation
from apps.portal.services import commercial_prepared as prepared
from apps.portal.services import (
    executive_commercial,
    financial_results,
)
from apps.portal.services import operational_results as store
from apps.portal.services.commercial_rates import load_rates
from apps.portal.services.executive_period import applied, parse
from apps.portal.services.financial_sources import LocalSheets
from core.data_cache import bump_revision

pytestmark = pytest.mark.django_db
NOW = datetime(2026, 11, 30, 16, tzinfo=UTC)


def payload(rate=20, day=NOW):
    return {
        "result": "success",
        "base_code": "USD",
        "rates": {"USD": 1, "MXN": rate},
        "time_last_update_unix": day.timestamp(),
    }


@pytest.fixture(autouse=True)
def sources(settings, monkeypatch):
    settings.FINANCIAL_PREPARED_ENABLED = True
    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    SheetSnapshot.objects.create(
        name="Backlog_Proyectos",
        synced_at=NOW,
        rows=[
            [
                "Account Name",
                "Opportunity Name",
                "Opportunity Stage",
                "Close Date",
                "Amount",
                "Currency",
                "Deal ID",
                "Fecha ultimo seguimiento",
            ],
            [
                "A",
                "Won",
                "Closed Won",
                "2026-11-01",
                100,
                "USD",
                "1",
                "2026-11-01",
            ],
            [
                "A",
                "Open",
                "Proposal",
                "2026-11-15",
                2000,
                "MXN",
                "2",
                "2026-11-01",
            ],
            [
                "A",
                "Open",
                "Proposal",
                "2026-11-15",
                2000,
                "MXN",
                "2",
                "2026-11-15",
            ],
            ["B", "Other month", "Proposal", "2026-10-01", 500, "USD", "3", ""],
        ],
    )
    SheetSnapshot.objects.create(
        name="DataRevenue",
        synced_at=NOW,
        rows=[
            [
                "Status",
                "Cliente",
                "Oportunidad",
                "Servicio",
                "ID",
                "Horas",
                "Fecha",
                "USD",
            ],
            [
                "Confirmed",
                "A",
                "Delivery",
                "RaaS",
                "A.1",
                10,
                "01/12/2026",
                250,
            ],
        ],
    )
    for name in ("get", "set", "get_many", "set_many", "delete", "delete_many"):
        monkeypatch.setattr(
            cache, name, Mock(side_effect=AssertionError("files"))
        )
    monkeypatch.setattr(
        "requests.sessions.Session.request",
        Mock(side_effect=AssertionError("network")),
    )


def test_prepared_summary_equals_native_and_reads_without_sources(monkeypatch):
    prepared.publish_rates(payload(), NOW)
    reader = LocalSheets()
    expected = executive_commercial._calculate_summary(reader=reader)
    assert expected["won"] == 100 and expected["open"] == 600
    assert (
        expected["open_count"] == 2 and expected["open_duplicates_removed"] == 1
    )
    assert expected["delivery"] == "250.00"
    assert prepared.prepare()["ok"]
    monkeypatch.setattr(
        executive_commercial,
        "_calculate_summary",
        Mock(side_effect=AssertionError("rebuild")),
    )
    assert executive_commercial.commercial_summary() == expected
    assert executive_commercial.warm_commercial_summary()["ok"] is True


def test_overlay_preserves_financial_document_and_does_not_duplicate_costs():
    prepared.publish_rates(payload(), NOW)
    assert prepared.prepare()["ok"]
    with financial_results.preparation_scope() as draft:
        draft.snapshot = {
            "loaded_at": "valid",
            "commercial": {"won": -1},
            "costs": {"cost": 123},
        }
        financial_results.publish(financial_results.identity(), draft)
    summary = financial_results.read_snapshot()
    assert summary["commercial"] == prepared.read()
    assert summary["costs"] == {"cost": 123}


def test_quote_and_source_changes_invalidate_only_correct_identity():
    prepared.publish_rates(payload(), NOW)
    assert prepared.prepare()["ok"]
    old = store.identity("commercial")
    other = store.identity("capacity")
    prepared.publish_rates(payload(25), NOW)
    assert store.identity("commercial") != old
    assert store.identity("capacity") == other
    assert prepared.read() is None
    assert prepared.prepare()["ok"]
    bump_revision()
    assert prepared.read() is None


def test_previous_month_quote_is_unavailable():
    previous = datetime(2026, 10, 30, 18, tzinfo=UTC)
    prepared.publish_rates(payload(day=previous), previous)
    with pytest.raises(ValueError):
        load_rates(timezone.localdate())
    assert prepared.prepare()["ok"] is False
    value = prepared.read()
    assert value["won"] == 100 and value["open"] == 500
    assert value["pending_usd"]
    assert value["fx_error"]


@pytest.mark.parametrize(
    "day", [datetime(2026, 10, 31, tzinfo=UTC), NOW + timedelta(days=2)]
)
def test_invalid_quote_does_not_replace_previous_source(day):
    prepared.publish_rates(payload(), NOW)
    previous = CommercialRateSnapshot.objects.get().document_id
    with pytest.raises(ValueError):
        prepared.publish_rates(payload(day=day), NOW)
    assert CommercialRateSnapshot.objects.get().document_id == previous


def test_periods_do_not_replace_each_other():
    prepared.publish_rates(payload(), NOW)
    assert prepared.prepare()["ok"]
    annual = prepared.read()
    with applied(parse({"periodo": "mes", "anio": "2026", "mes": "11"})):
        assert prepared.read() is None
        assert prepared.prepare()["ok"]
        assert prepared.read()["open"] == 100
    assert prepared.read() == annual


def test_missing_delivery_preserves_sales_and_partial_flag():
    prepared.publish_rates(payload(), NOW)
    SheetSnapshot.objects.filter(name="DataRevenue").delete()
    result = prepared.prepare()
    assert not result["ok"]
    assert prepared.read()["won"] == 100
    assert prepared.read()["delivery"] is None
    assert not OperationalPreparation.objects.get(kind="commercial").complete


def test_missing_backlog_does_not_publish_fake_zero():
    SheetSnapshot.objects.filter(name="Backlog_Proyectos").delete()
    assert not prepared.prepare()["ok"]
    assert prepared.read() is None
    with pytest.raises(ValueError):
        executive_commercial.commercial_summary()


def test_input_change_during_preparation_is_not_published(monkeypatch):
    native = executive_commercial._calculate_summary

    def changed(**kwargs):
        result = native(**kwargs)
        bump_revision()
        return result

    monkeypatch.setattr(executive_commercial, "_calculate_summary", changed)
    with pytest.raises(ValueError):
        prepared.prepare()
    assert not OperationalPreparation.objects.filter(kind="commercial").exists()


def test_commands_are_read_only_without_apply(monkeypatch):
    sync = Mock(side_effect=AssertionError("download"))
    monkeypatch.setattr(
        "apps.portal.management.commands.sync_commercial_rates.sync_rates", sync
    )
    call_command("sync_commercial_rates", stdout=StringIO())
    call_command("prepare_commercial_results", stdout=StringIO())
    assert not CommercialRateSnapshot.objects.exists()
    assert not OperationalPreparation.objects.filter(kind="commercial").exists()


def test_sync_rates_uses_only_public_endpoint(monkeypatch):
    response = Mock()
    response.json.return_value = payload()
    get = Mock(return_value=response)
    monkeypatch.setattr(
        "apps.portal.services.commercial_prepared.requests.get", get
    )
    assert prepared.sync_rates()["ok"]
    get.assert_called_once_with(prepared.RATE_URL, timeout=(5, 15))
    assert load_rates(timezone.localdate())["rates"]["MXN"] == 20


def test_financial_overlay_drops_earlier_embedded_commercial():
    with financial_results.preparation_scope() as draft:
        draft.snapshot = {"loaded_at": "valid", "commercial": {"won": 999}}
        financial_results.publish(financial_results.identity(), draft)
    assert "commercial" not in financial_results.read_snapshot()


def test_prepare_known_periods_includes_existing_financial_period():
    prepared.publish_rates(payload(), NOW)
    with applied(parse({"periodo": "mes", "anio": "2026", "mes": "10"})):
        with financial_results.preparation_scope() as draft:
            draft.snapshot = {"loaded_at": "valid"}
            financial_results.publish(financial_results.identity(), draft)
    assert all(result["ok"] for result in prepared.prepare_known_periods())
    assert OperationalPreparation.objects.filter(kind="commercial").count() == 2


def test_sync_read_sources_also_updates_quote(monkeypatch):
    from apps.datastore.management.commands import sync_datastore

    command = Mock()
    monkeypatch.setattr(sync_datastore, "call_command", command)
    assert (
        sync_datastore.Command().sync_read_sources({"sin_azure": False}) == []
    )
    assert command.call_args_list[0].args[0] == "sync_read_sources"
    assert command.call_args_list[1].args[0] == "sync_commercial_rates"
    assert command.call_args_list[1].kwargs["apply"] is True


def test_sync_prepares_commercial_after_local_updates(monkeypatch):
    from apps.datastore.management.commands import sync_datastore

    monkeypatch.setattr(sync_datastore.Command, "selected_steps", lambda *a: [])
    monkeypatch.setattr(financial_results, "prepare_known_periods", lambda: [])
    monkeypatch.setattr(store, "prepare_known_periods", lambda: [])
    build = Mock(return_value=[{"ok": True}])
    monkeypatch.setattr(prepared, "prepare_known_periods", build)
    call_command("sync_datastore", stdout=StringIO())
    build.assert_called_once()


def test_forced_preparation_in_db_mode_does_not_invalidate_files(monkeypatch):
    from django.http import HttpResponse

    from apps.portal.services import executive_refresh
    from core.utils.source_refresh import force_sources

    prepared.publish_rates(payload(), NOW)
    monkeypatch.setattr(
        "apps.portal.services.financial_cache.warm_financial",
        lambda **kwargs: {"ok": True},
    )
    monkeypatch.setattr(
        "apps.portal.services.executive_operations.warm_operations",
        lambda **kwargs: {"ok": True},
    )
    monkeypatch.setattr(
        "apps.portal.views.ejecutiva",
        lambda request: HttpResponse('<body data-portal-ready="true">'),
    )
    token = force_sources.set(True)
    try:
        assert executive_refresh._prepare("forzar_fuentes=1") is False
        assert prepared.read()["won"] == 100
    finally:
        force_sources.reset(token)

"""Persistent financial cuts preserve periods, evidence and atomicity."""

from datetime import date
from unittest.mock import patch

import pytest
from django.db import transaction

from apps.datastore.models import SheetSnapshot
from apps.portal.models import FinancialPreparation, FinancialProjectCost
from apps.portal.services import financial_results as store
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.financial_cache import cached_financial_snapshot
from apps.portal.services.revenue_costs import (
    cached_project_cost,
    calculate_project_cost,
    cost_summary,
)
from core.data_cache import bump_revision
from core.sheets.store_read_cache import save_snapshot

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def persistent_mode(settings):
    settings.FINANCIAL_PREPARED_ENABLED = True


def cost(pid="A", amount=10):
    return {
        "id": pid,
        "cost": amount,
        "hours": 1,
        "complete": True,
        "entries": {"shared": amount},
        "entry_months": {"shared": "2026-01"},
        "entry_details": {"shared": {"rate": amount, "person": "Ana"}},
        "people": [],
        "financial_grouping_version": 3,
        "entry_metadata_version": 2,
        "sprints": [{"people": []}],
    }


def publish(values=None, errors=None, complete=True):
    inputs = store.identity()
    with store.preparation_scope() as state:
        state.costs.update(values or {"a": cost()})
        state.errors.update(errors or {})
        state.snapshot = {
            "revenue": {"total": "100.00"},
            "costs": {"complete": complete},
            "loaded_at": "2026-11-28T12:00:00-06:00",
            "query_errors": [] if complete else ["Falta tarifa"],
        }
        store.publish(inputs, state)
    return inputs


def test_snapshot_and_costs_survive_unavailable_cache_backend():
    publish()
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
    ):
        assert cached_financial_snapshot()["revenue"]["total"] == "100.00"
        assert cached_project_cost("A") == cost()
        assert calculate_project_cost("A")["cost"] == 10
    assert FinancialPreparation.objects.count() == 1
    assert FinancialProjectCost.objects.count() == 1


def test_prepared_audits_are_private_storage_and_do_not_recalculate():
    from apps.portal.services.cost_audit_cache import prepared_summary

    with store.preparation_scope() as state:
        state.snapshot = {
            "revenue": {"total": "100"},
            "query_errors": [],
            "_cost_audits": {"": {"projects": [], "cost": 0, "pending": 0}},
        }
        store.publish(store.identity(), state)
    assert "_cost_audits" not in store.read_snapshot()
    with patch(
        "apps.portal.services.revenue_costs.cost_summary",
        side_effect=AssertionError,
    ):
        assert prepared_summary()["pending"] == 0


def test_periods_default_scope_and_observation_date_are_separate(monkeypatch):
    publish()
    period = ExecutivePeriod(date(2026, 1, 1), date(2026, 9, 30), "rango")
    with applied(period):
        assert store.read_snapshot() == {}
        publish({"a": cost(amount=20)})
        assert cached_project_cost("A")["cost"] == 20
    assert cached_project_cost("A")["cost"] == 10
    with applied(ExecutivePeriod(date(2026, 1, 1), date(2026, 12, 31), "anio")):
        assert store.read_snapshot() == {}
    monkeypatch.setattr(store.timezone, "localdate", lambda: date(2027, 1, 1))
    assert store.read_snapshot() == {}
    assert cached_project_cost("A") is None


def test_source_update_invalidates_old_results_without_using_last_known():
    publish()
    save_snapshot("DataRevenue", [["Changed"]])
    assert store.read_snapshot() == {}
    assert cached_project_cost("A") is None
    assert FinancialPreparation.objects.count() == 1


def test_source_change_during_job_prevents_publication():
    inputs = store.identity()
    with store.preparation_scope() as state:
        state.snapshot = {"query_errors": []}
        bump_revision()
        with pytest.raises(ValueError, match="fuentes cambiaron"):
            store.publish(inputs, state)
    assert FinancialPreparation.objects.count() == 0


def test_publication_failure_rolls_back_the_snapshot_and_projects():
    publish()
    original = store.read_snapshot()
    with pytest.raises(RuntimeError), transaction.atomic():
        publish({"a": cost(amount=20)})
        raise RuntimeError("abort")
    assert store.read_snapshot() == original
    assert cached_project_cost("A")["cost"] == 10


def test_partial_retry_does_not_replace_complete_cut_of_same_sources():
    publish()
    publish({"a": cost(amount=0)}, complete=False)
    assert cached_project_cost("A")["cost"] == 10
    assert store.read_snapshot()["query_errors"] == []


def test_partial_cut_keeps_link_errors_and_original_entry_evidence():
    publish(errors={"unknown": "Sin vínculo Clockify"}, complete=False)
    assert store.cost_error("UNKNOWN") == "Sin vínculo Clockify"
    assert cached_project_cost("UNKNOWN") is None
    assert cached_project_cost("A")["entry_details"]["shared"]["rate"] == 10
    assert store.read_snapshot()["query_errors"]


def test_summary_preserves_deduplication_by_original_entry():
    save_snapshot(
        "DataRevenue",
        [
            [
                "Status",
                "Cuenta",
                "Oportunidad",
                "Servicio",
                "Proyecto",
                "",
                "Fecha",
                "USD",
            ],
            [
                "Invoiced",
                "Cuenta",
                "Venta A",
                "RaaS",
                "A",
                "",
                "2026-01-01",
                100,
            ],
            [
                "Invoiced",
                "Cuenta",
                "Venta B",
                "RaaS",
                "B",
                "",
                "2026-01-01",
                100,
            ],
        ],
    )
    publish({"a": cost("A"), "b": cost("B")})
    with patch("django.core.cache.cache.get", side_effect=AssertionError):
        result = cost_summary(ids=["A", "B"])
    assert result["cost"] == 10
    assert result["deduplicated_entries"] == 1
    assert len(result["projects"]) == 2


def test_preparation_is_job_local_and_not_visible_before_publication():
    with store.preparation_scope():
        store.record_cost("A", cost())
        assert cached_project_cost("A") == cost()
        assert FinancialProjectCost.objects.count() == 0
    assert cached_project_cost("A") is None


def test_reading_an_unprepared_project_never_downloads_sources():
    with patch("requests.sessions.Session.request", side_effect=AssertionError):
        with pytest.raises(ValueError, match="pendientes de preparar"):
            calculate_project_cost("A")
    assert SheetSnapshot.objects.count() == 0


def test_limited_scope_cannot_read_other_accounts():
    from apps.access.scope import AccessScope
    from apps.portal.services.margins_screen import load_margins
    from apps.portal.services.opportunity_profitability import (
        build_opportunities,
    )
    from tests.portal.test_opportunity_profitability import reader

    data = build_opportunities(
        reader(
            [
                "Confirmed",
                "Acme",
                "A1",
                "RaaS",
                "A",
                0,
                "2026-03-01",
                100,
                "50%",
            ],
            [
                "Confirmed",
                "Beta",
                "B1",
                "RaaS",
                "B",
                0,
                "2026-03-01",
                200,
                "50%",
            ],
        )
    )
    with store.preparation_scope() as state:
        state.snapshot = {"opportunities": data, "query_errors": []}
        store.publish(store.identity(), state)
    scoped = load_margins("", AccessScope.limited(accounts=["Acme"]))
    assert {row["account"] for row in scoped["opportunities"]} == {"Acme"}
    assert {row["account"] for row in scoped["accounts"]} == {"Acme"}


def test_prepared_audit_uses_db_and_keeps_details():
    from apps.portal.services.cost_audit_cache import prepared_summary

    save_snapshot(
        "DataRevenue",
        [
            [
                "Status",
                "Cuenta",
                "Oportunidad",
                "Servicio",
                "Proyecto",
                "",
                "Fecha",
                "USD",
            ],
            ["Confirmed", "Acme", "A1", "RaaS", "A", "", "2026-01-01", 100],
        ],
    )
    publish()
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
    ):
        result = prepared_summary("Acme")
    assert result["prepared_details"]["a"]["revenue"] == 100
    assert result["prepared_details"]["a"]["gross_profit"] == 90
    assert result["deduplicated_entries"] == 1


def test_same_period_job_lock_prevents_duplicate_preparation():
    from apps.datastore.services.locks import sync_lock

    name = "financial:" + store.identity()["signature"][:30]
    with (
        sync_lock(name, 7200),
        patch(
            "apps.portal.services.financial_cache._prepare_financial",
            side_effect=AssertionError,
        ),
    ):
        assert store.prepare()["ok"] is False


def test_daily_sync_prepares_known_financial_periods(monkeypatch):
    from unittest.mock import Mock

    from django.core.management import call_command

    from apps.datastore.management.commands.sync_datastore import Command

    prepare = Mock(return_value=[])
    monkeypatch.setattr(store, "prepare_known_periods", prepare)
    monkeypatch.setattr(Command, "sync_sheets", lambda self: [])
    call_command("sync_datastore", pasos="hojas")
    prepare.assert_called_once()


def test_local_sheet_objects_keep_original_reader_rules():
    from apps.portal.services.financial_sources import LocalSheets
    from core.sheets.repository import build_row_object

    rows = [[" ID ", "Recurso", "Horas"], ["A", "Ana", 2], ["", None, ""]]
    save_snapshot("Ejemplo", rows)
    assert LocalSheets().read_as_objects("Ejemplo") == [
        build_row_object(rows[0], rows[1])
    ]


def test_cost_api_reads_partial_cut_and_detail_without_cache(client, settings):
    settings.ACCESS_ENFORCED = False
    save_snapshot(
        "DataRevenue",
        [
            [
                "Status",
                "Cuenta",
                "Oportunidad",
                "Servicio",
                "Proyecto",
                "",
                "Fecha",
                "USD",
            ],
            ["Confirmed", "Acme", "A1", "RaaS", "A", "", "2026-01-01", 100],
            ["Confirmed", "Acme", "U1", "RaaS", "U", "", "2026-01-01", 100],
        ],
    )
    publish(errors={"u": "Vínculo pendiente"}, complete=False)
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
        patch("requests.sessions.Session.request", side_effect=AssertionError),
    ):
        summary = client.get("/ejecutiva/costos/")
        detail = client.get("/ejecutiva/costos/", {"id": "A", "nombre": "Acme"})
    assert summary.status_code == detail.status_code == 200
    assert summary.json()["pending"] == 1
    assert summary.json()["preparing"] is False
    assert detail.json()["gross_profit"] == 90

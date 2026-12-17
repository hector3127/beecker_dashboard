"""Prepared projections retain native values, versions and access filtering."""

from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest

from apps.access.scope import AccessScope
from apps.datastore.models import EvaExtraction
from apps.portal.models import OperationalPreparation
from apps.portal.services import eva4
from apps.portal.services import operational_results as store
from apps.portal.services.capacity_range import range_month
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.operational_codec import decode, encode
from core.data_cache import bump_revision
from tests.portal.test_eva4 import HEADER, row

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def persistent_mode(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = True


def publish(kind="executive", value=None, params=None, complete=True):
    inputs = store.identity(kind, params)
    with store.preparation_scope() as state:
        store.stage(
            kind,
            params or {},
            value or {"summary": {"burn": 3.75}},
            complete=complete,
        )
        store.publish(state, inputs["source_revision"])


def test_codec_preserves_types_and_source_tag_like_values():
    value = {
        ("p", 1): {
            "date": date(2026, 1, 1),
            "dt": datetime(2026, 1, 1, tzinfo=UTC),
        },
        "sets": ({Decimal("1.010")}, frozenset({("a", 2)})),
        "tags": ["date", "not a date"],
    }
    actual = decode(encode(value))
    assert actual == value
    assert isinstance(actual["sets"][0], set)
    assert isinstance(actual[("p", 1)]["date"], date)
    with pytest.raises(ValueError, match="Unsupported"):
        encode(object())
    with pytest.raises(ValueError, match="Unknown"):
        decode(["unknown", []])


def test_reads_do_not_use_file_cache_network_or_recalculate():
    from apps.portal.services.executive_operations import operations_summary

    publish()
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
        patch("requests.sessions.Session.request", side_effect=AssertionError),
        patch(
            "apps.portal.services.executive_operations.population",
            side_effect=AssertionError,
        ),
    ):
        assert operations_summary() == {"burn": 3.75}
    assert OperationalPreparation.objects.count() == 1


def test_period_day_cut_and_month_isolation(monkeypatch):
    publish()
    publish("eva1", {"rows": [], "extraction_id": None}, {"cut": "2026-10-01"})
    publish("eva4", {"available": True}, {"month": "2026-10"})
    with applied(ExecutivePeriod(date(2026, 1, 1), date(2026, 9, 30), "rango")):
        assert store.read("executive") is None
        assert store.read("eva4", {"month": "2026-10"})["available"]
        publish(value={"summary": {"burn": 9}})
    assert store.read("executive")["summary"]["burn"] == 3.75
    assert store.read("eva4", {"month": "2026-11"}) is None
    assert store.read("eva1", {"cut": "2026-10-02"}) is None
    monkeypatch.setattr(store.timezone, "localdate", lambda: date(2027, 1, 1))
    assert store.read("executive") is None


@pytest.mark.parametrize(
    "setting,value",
    [
        ("OPERATIONS_CAPACITY_CUTOFF", "2026-11-27T23:00:00-06:00"),
        ("EVA_MONTHLY_CLOSES_ENABLED", True),
        ("CLOCKIFY_WORKSPACE_ID", "different-workspace"),
        ("GOOGLE_SPREADSHEET_ID", "different-sheet"),
        ("AZURE_DEVOPS_PAT", "different-local-test-token"),
    ],
)
def test_rule_config_invalidates_prepared_inputs(settings, setting, value):
    publish()
    setattr(settings, setting, value)
    assert store.read("executive") is None


def test_source_revision_invalidates_without_serving_prior_generation():
    publish()
    bump_revision()
    assert store.read("executive") is None


def test_eva4_explains_missing_preparation_after_a_source_update(monkeypatch):
    monkeypatch.setattr(store.timezone, "localdate", lambda: date(2026, 10, 31))
    publish("eva4", {"available": True}, {"month": "2026-10"})
    bump_revision()
    with patch.object(eva4, "_calculate_eva4", side_effect=AssertionError):
        report = eva4.load_eva4("2026-10")
    assert report["available"] is False
    assert report["month"] == "2026-10"
    assert "pendiente de preparar" in report["error"]
    assert "summary" not in report
    assert OperationalPreparation.objects.count() == 1


def test_source_change_aborts_whole_publication():
    revision = store.identity("executive")["source_revision"]
    with store.preparation_scope() as state:
        store.stage("executive", {}, {"summary": {}})
        bump_revision()
        with pytest.raises(ValueError, match="fuentes cambiaron"):
            store.publish(state, revision)
    assert not OperationalPreparation.objects.exists()


def test_partial_cannot_replace_complete_same_source_cut():
    publish()
    publish(value={"summary": {"burn": None}}, complete=False)
    assert store.read("executive")["summary"]["burn"] == 3.75
    assert OperationalPreparation.objects.get().complete


def test_publication_is_atomic_when_later_document_fails():
    from apps.datastore.services.evidence_store import store_document

    revision = store.identity("executive")["source_revision"]
    calls = 0

    def fail_second(value):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ValueError("failed write")
        return store_document(value)

    with store.preparation_scope() as state:
        store.stage("executive", {}, {"summary": {}})
        store.stage("eva4", {"month": "2026-10"}, {"available": True})
        with patch.object(store, "store_document", side_effect=fail_second):
            with pytest.raises(ValueError, match="failed write"):
                store.publish(state, revision)
    assert not OperationalPreparation.objects.exists()


def test_eva1_preserves_original_extraction_and_projection_rows():
    run = EvaExtraction.objects.create(
        cut=date(2026, 10, 1),
        started_at=datetime.now(UTC),
        published=True,
    )
    rows = [{"display_id": "P_S1", "burn": Decimal("2.75")}]
    publish(
        "eva1", {"extraction_id": run.pk, "rows": rows}, {"cut": "2026-10-01"}
    )
    assert store.eva1_inputs(date(2026, 10, 1)) == (run, rows)


def test_eva4_date_types_and_scope_are_applied_after_loading():
    second = row("2")
    second[0], second[2] = "Hidden", "ROC.HIDDEN.001"
    report = eva4.build_eva4([HEADER, row(), second], date(2026, 10, 1))
    publish("eva4", report, {"month": "2026-10"})
    with patch.object(eva4, "_calculate_eva4", side_effect=AssertionError):
        result = eva4.load_eva4("2026-10")
    assert isinstance(result["processes"][0]["finish"], date)
    actual = eva4.restrict(
        result, AccessScope.limited(projects=["ROC.NSC.001"]), date(2026, 10, 1)
    )
    expected = eva4.restrict(
        report, AccessScope.limited(projects=["ROC.NSC.001"]), date(2026, 10, 1)
    )
    assert actual == expected
    assert len(actual["processes"]) == 1


def test_eva3_retains_native_consumption_formula_and_prepared_batch_limit(
    monkeypatch,
):
    from apps.ejecutivo import rpc
    from apps.portal.services.eva_loader import load_eva1
    from tests.ejecutivo.test_aer_tym import build_mpb_row, build_values
    from tests.fakes import InMemorySheetRepository

    source = InMemorySheetRepository(
        {
            "MPB": build_values(
                build_mpb_row(
                    cliente="Client",
                    id="AER.P.001",
                    service="AER",
                    inicio="2026-01-01",
                    fin="2027-01-01",
                    estatus="En progreso",
                    horas=100,
                )
            )
        }
    )
    monkeypatch.setattr(store, "reader", lambda: source)
    monkeypatch.setattr(
        store, "loader", lambda: Mock(load_project=Mock(return_value=[]))
    )
    with store.preparation_scope() as state:
        store._prepare_eva3()
        store.publish(state, store.identity("eva3")["source_revision"])
    result = rpc.get_aer_tym_consumption(["AER.P.001", "missing", "ignored"])
    assert len(result["items"]) == 2
    assert result["items"][0]["burn"] == 0
    assert "error" in result["items"][1]
    with patch.object(
        rpc, "_calculate_aer_tym_summary", side_effect=AssertionError
    ):
        assert load_eva1().error == ""


def test_missing_eva4_optional_source_is_reported_not_ignored(monkeypatch):
    source = Mock(rows={"__sheet_ids__": {"EVA-04 Report": 12}})
    source.read_values.return_value = [HEADER, row()]
    source.sheet_exists.return_value = False
    monkeypatch.setattr(store, "reader", lambda: source)
    with pytest.raises(ValueError, match="Falta sincronizar.*EVA-04"):
        eva4._calculate_eva4("2026-10")


def test_capacity_range_keeps_native_daily_prorating_and_month_totals():
    team = {
        "resumen": {"base": 88, "registradas": 5, "facturables": 3},
        "jornada": 8,
        "personas": [{"capacidadHoras": 88}],
        "daily_registered": {"2026-10-01": 2, "2026-10-02": 3},
        "daily_billable": {"2026-10-01": 2, "2026-10-02": 1},
    }
    publish("capacity", team, {"month": "2026-10"})
    with patch(
        "apps.portal.services.capacity_range.build_team_capacity",
        side_effect=AssertionError,
    ):
        partial = range_month("2026-10", date(2026, 10, 1), date(2026, 10, 2))
        whole = range_month("2026-10", date(2026, 10, 1), date(2026, 10, 31))
    assert partial["base"] == 8 and partial["consumed"] == 5
    assert partial["estimated"]
    assert whole["base"] == 88 and whole["billable"] == 3
    assert not whole["estimated"]


def test_unprepared_capacity_does_not_start_a_job():
    assert (
        range_month(
            "2026-10", date(2026, 10, 1), date(2026, 10, 31), prepare=True
        )
        is None
    )


def test_command_is_readonly_without_apply():
    from django.core.management import call_command

    with patch.object(store, "prepare", side_effect=AssertionError):
        call_command("prepare_operational_results")
    assert not OperationalPreparation.objects.exists()


def test_daily_sync_prepares_known_operational_reports(monkeypatch):
    from django.core.management import call_command

    from apps.datastore.management.commands.sync_datastore import Command

    prepare = Mock(return_value=[])
    monkeypatch.setattr(store, "prepare_known_periods", prepare)
    monkeypatch.setattr(Command, "sync_sheets", lambda self: [])
    call_command("sync_datastore", pasos="hojas")
    prepare.assert_called_once()


def test_same_period_job_lock_prevents_duplicate_work():
    from apps.datastore.services.locks import sync_lock

    name = "operational:" + store.identity("executive")["signature"][:28]
    with (
        sync_lock(name, 7200),
        patch(
            "apps.portal.services.executive_operations._prepare_operations",
            side_effect=AssertionError,
        ),
    ):
        assert store.prepare()["ok"] is False


def test_existing_partial_reports_remain_partial_on_stale_only_preparation():
    today = store.timezone.localdate()
    publish("executive", complete=False)
    publish("executive_summary", complete=False)
    publish("eva3")
    publish("eva1", params={"cut": today.isoformat()})
    publish("eva4", params={"month": today.strftime("%Y-%m")})
    with patch(
        "apps.portal.services.executive_operations._prepare_operations",
        side_effect=AssertionError,
    ):
        result = store.prepare(only_stale=True)
    assert not result["ok"]
    assert "parciales" in result["error"]


def test_known_months_reuse_annual_index_and_keep_unavailable_visible(
    monkeypatch,
):
    source = Mock(
        rows={},
        sheet_exists=Mock(return_value=False),
        read_values=Mock(return_value=[HEADER, row()]),
        prefetch=Mock(),
    )
    monkeypatch.setattr(store, "reader", lambda: source)
    index = Mock(return_value={})
    monkeypatch.setattr(
        "apps.portal.services.eva4_index.use_store", lambda year: True
    )
    monkeypatch.setattr(
        "apps.datastore.services.stored_base.build_hour_index_from_store", index
    )
    monkeypatch.setattr(eva4, "enrich_hours", lambda *args, **kwargs: None)
    monkeypatch.setattr(eva4, "clockify_project_map", lambda *args: {})
    assert store._prepare_month_reports(["2026-09", "2026-10"])["ok"]
    assert index.call_count == 1
    assert eva4.load_eva4("2026-09")["available"]
    assert eva4.load_eva4("2026-10")["available"]
    assert not eva4.load_eva4("2026-08")["available"]


def test_sync_keeps_optional_eva4_limits_locally():
    from apps.datastore.models import SheetSnapshot
    from apps.datastore.services.sheet_sync import sync_sheets

    names = {
        "ROC": 1,
        "EVA-04 Report": 2,
        "ROC | Desgloce por Bot 2026": 3,
        "unrelated": 4,
    }
    repository = Mock(
        sheet_ids=Mock(return_value=names),
        sheet_exists=Mock(return_value=True),
        read_values=Mock(return_value=[["Header"], [12]]),
    )
    sync_sheets(repository, names=["ROC"])
    assert set(SheetSnapshot.objects.values_list("name", flat=True)) == {
        "ROC",
        "EVA-04 Report",
        "ROC | Desgloce por Bot 2026",
        "__sheet_ids__",
    }

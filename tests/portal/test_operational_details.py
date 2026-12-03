"""Monthly projections preserve corrections, source scope and native tags."""

from copy import deepcopy
from dataclasses import asdict
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from apps.datastore.models import FacturabilityClose, FacturabilityCorrection
from apps.portal.models import OperationalPreparation
from apps.portal.services import facturability_loader as billing
from apps.portal.services import operational_details as details
from apps.portal.services import operational_results as store
from apps.portal.services.operational_sources import (
    manager_monthly_history,
    tagged_investment,
)
from core.data_cache import bump_revision
from core.time_entries.models import TimeEntry

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def mode(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = True


def publish(kind, params, value, complete=True):
    with store.preparation_scope() as state:
        store.stage(kind, params, value, complete=complete)
        store.publish(state, store.identity(kind, params)["source_revision"])


def project(pid="A", **values):
    return SimpleNamespace(
        project_id=pid,
        name=values.get("name", pid),
        client=values.get("client", "Acme"),
        manager="Ana",
        service="IXB",
        start=values.get("start", "2026-01-01"),
        end="2026-12-31",
        budget=100,
    )


def test_month_sources_keep_native_payload_without_cache_or_recalculation():
    original = billing.MonthSources(
        "2026-10",
        {
            "ok": True,
            "detalle": [{"horas": 1.75}],
            "plantilla": [{"nombre": "Ana", "capacidad_horas": 176}],
            "nota": "Fuente original",
        },
    )
    publish("facturability", {"month": "2026-10"}, asdict(original))
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
        patch.object(
            billing, "_calculate_month_sources", side_effect=AssertionError
        ),
        patch("requests.sessions.Session.request", side_effect=AssertionError),
    ):
        assert billing.load_month_sources("2026-10") == original
        assert billing.peek_month_sources("2026-10") == original
        assert billing.peek_month_sources("2026-09") is None
    assert OperationalPreparation.objects.count() == 1


def test_unprepared_month_does_not_become_zero_or_make_remote_calls():
    with patch.object(billing, "read_gse_month", side_effect=AssertionError):
        source = billing.load_month_sources("2026-10")
    assert source.error and not source.gse
    assert not OperationalPreparation.objects.exists()


def test_partial_source_survives_storage_with_original_reason():
    original = billing.MonthSources("2026-10", error="GSE: sin descarga")
    publish("facturability", {"month": "2026-10"}, asdict(original), False)
    assert billing.load_month_sources("2026-10") == original


def test_correction_change_invalidates_only_its_month_without_revision_bump():
    for month in ("2026-09", "2026-10"):
        publish(
            "facturability",
            {"month": month},
            asdict(billing.MonthSources(month, {"ok": True})),
        )
    executive = store.identity("executive")
    FacturabilityCorrection.objects.create(
        month=date(2026, 10, 1), payload={"hours": 8}
    )
    assert billing.load_month_sources("2026-10").error
    assert not billing.load_month_sources("2026-09").error
    assert store.identity("executive") == executive


def test_source_revision_invalidates_month():
    publish(
        "facturability",
        {"month": "2026-10"},
        asdict(billing.MonthSources("2026-10", {"ok": True})),
    )
    bump_revision()
    assert billing.load_month_sources("2026-10").error


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "Renamed"),
        ("client", "Other"),
        ("budget", 200),
        ("start", "2026-02-01"),
        ("manager", "Beto"),
    ],
)
def test_selection_identity_tracks_metadata_and_dates(field, value):
    original = project()
    first = details.selection_parameters([original])
    setattr(original, field, value)
    assert details.selection_parameters([original]) != first


def test_reordered_selection_same_identity_but_scope_and_dates_are_separate():
    a, b = project(), project("B")
    first = details.selection_parameters([a, b])
    assert details.selection_parameters([b, a]) == first
    assert details.selection_parameters([a]) != first
    assert details.selection_parameters([a, b], suspended=True) != first
    assert (
        details.selection_parameters(
            [a, b], date_range=(date(2026, 1, 1), date(2026, 2, 1))
        )
        != first
    )


def test_prepared_investment_skips_loader_and_preserves_record_deduplication(
    monkeypatch,
):
    projects = [project("A_S1"), project("A_S2")]
    entry = TimeEntry(
        "shared",
        "A",
        "Ana",
        datetime(2026, 7, 1, tzinfo=UTC),
        2.25,
        False,
        0,
        tags=("INV_OPERATIVA",),
    )
    loader = Mock(load_project=Mock(return_value=[entry, entry]))
    monkeypatch.setattr(store, "loader", lambda **kwargs: loader)
    with store.preparation_scope() as state:
        original = tagged_investment(projects)
        store.publish(state, store.identity("investment")["source_revision"])
    with patch.object(store, "loader", side_effect=AssertionError):
        assert tagged_investment(projects) == original
    assert original["totals"]["operational"] == 2.25
    assert len(original["records"]) == 1


def test_uncached_filter_uses_readonly_local_calculation_without_publishing(
    monkeypatch,
):
    loader = Mock(load_project=Mock(return_value=[]))
    monkeypatch.setattr(store, "loader", lambda **kwargs: loader)
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
    ):
        value = tagged_investment([project("LIMITED")])
    assert value["complete"]
    assert value["projects"] == 1
    assert not OperationalPreparation.objects.exists()


def test_prepared_history_never_reuses_a_broader_project_selection():
    params = {
        "manager": "Ana",
        **details.selection_parameters([project(), project("B")]),
    }
    publish(
        "manager_history",
        params,
        {"complete": True, "monthly": [], "marker": "broad"},
    )
    with patch.object(store, "reader", side_effect=AssertionError):
        assert (
            manager_monthly_history("Ana", [project(), project("B")])["marker"]
            == "broad"
        )
        with pytest.raises(AssertionError):
            manager_monthly_history("Ana", [project()])


def test_missing_synced_month_is_explicit_and_never_downloaded():
    with patch.object(billing, "MonthReportLoader", side_effect=AssertionError):
        value = billing.read_gse_month("2026-12")
    assert not value["ok"]
    assert "sincronizado" in value["error"]


def test_detail_job_lock_prevents_work():
    from apps.datastore.services.locks import sync_lock

    with sync_lock("operational:details", 7200):
        assert not details.prepare_details(months=[])["ok"]


def test_detail_job_failure_does_not_publish_half_a_month(monkeypatch):
    monkeypatch.setattr(
        billing,
        "_calculate_month_sources",
        lambda month: billing.MonthSources(month, {"ok": True}),
    )
    monkeypatch.setattr(
        details, "_prepare_investment", Mock(side_effect=ValueError("failed"))
    )
    with pytest.raises(ValueError, match="failed"):
        details.prepare_details(months=["2026-10"])
    assert not OperationalPreparation.objects.exists()


def test_details_keep_existing_partial_investment_status(monkeypatch):
    monkeypatch.setattr(
        details,
        "_prepare_investment",
        lambda: [{"complete": False, "error": "Proyecto sin vínculo"}],
    )
    result = details.prepare_details(months=[], only_stale=True)
    assert not result["ok"] and result["error"] == "Proyecto sin vínculo"


def test_correction_refresh_and_write_are_atomic_and_visible_immediately(
    client, monkeypatch
):
    from apps.portal.services import facturability_corrections as corrections

    raw = {
        "ok": True,
        "mes": "2026-10",
        "capacidadInicial": True,
        "plantilla": [{"nombre": "Ana", "rol": "DEV", "capacidad_horas": 176}],
        "detalle": [],
    }
    sync = Mock()
    locked = sync.objects.select_for_update.return_value
    locked.filter.return_value.first.return_value = True
    monkeypatch.setattr(corrections, "ClockifyMonthSync", sync)
    monkeypatch.setattr(
        billing, "read_gse_month", lambda *args, **kwargs: deepcopy(raw)
    )
    prior = (
        FacturabilityClose.objects.filter(month="2026-10-01", view="general")
        .order_by("revision")
        .first()
    )
    previous_metrics = deepcopy(prior.metrics)
    url = "/api/v1/screens/facturabilidad/correcciones/"
    body = {
        "month": "2026-10",
        "person": "Ana",
        "kind": "capacity",
        "action": "save",
        "hours": 168,
    }
    with patch(
        "django.core.cache.cache.delete_many", side_effect=AssertionError
    ):
        response = client.post(url, body, content_type="application/json")
    assert response.status_code == 200, response.content
    assert (
        billing.load_month_sources("2026-10").gse["plantilla"][0][
            "capacidad_horas"
        ]
        == 168
    )
    prior.refresh_from_db()
    assert prior.metrics == previous_metrics
    count = FacturabilityCorrection.objects.count()
    with patch.object(
        details,
        "prepare_facturability_month",
        side_effect=ValueError("cannot prepare"),
    ):
        response = client.post(
            url, {**body, "hours": 160}, content_type="application/json"
        )
    assert response.status_code == 400
    assert FacturabilityCorrection.objects.count() == count
    assert (
        billing.load_month_sources("2026-10").gse["plantilla"][0][
            "capacidad_horas"
        ]
        == 168
    )

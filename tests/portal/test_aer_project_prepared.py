"""Native AER parity, source write-back and independence from file caches."""

from copy import deepcopy
from dataclasses import asdict
from unittest.mock import Mock, patch

import pytest
from django.core.management import call_command
from django.test import Client
from django.utils import timezone

from apps.aer import rpc
from apps.aer.constants import (
    MANUAL_SHEETS,
    SHEET_EVALUATIONS,
    SHEET_PLAN,
    SHEET_RISKS,
)
from apps.aer.services import dashboard
from apps.aer.services.manual_store import AerStore
from apps.datastore.models import SheetSnapshot
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.models import OperationalPreparation
from apps.portal.services import aer_project_results as results
from apps.portal.services import aer_source_actions as writes
from apps.portal.services import operational_results as store
from apps.portal.services.facturability_loader import (
    MonthSources,
    load_month_sources,
)
from core.data_cache import read_revision
from core.exceptions import SheetsError
from tests.aer.test_aer_parity import (
    DATA,
    NOW,
    SheetsLikeRepository,
    hours_loader,
    initial_value,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def aer_sources(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    repo = SheetsLikeRepository(
        {
            name: [[initial_value(cell) for cell in row] for row in rows]
            for name, rows in DATA["SHEETS"].items()
        }
    )
    # Preserve fully native conversion, deduplication and header order.
    native = dashboard.build_dashboard(
        AerStore(repo, repo, NOW), "AER.001", hours_loader
    )
    for name, rows in repo.sheets.items():
        writes.mirror(name, rows)
    repo.sheet_ids = lambda: {name: i for i, name in enumerate(repo.sheets)}
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: repo)
    monkeypatch.setattr(
        store, "loader", lambda **kwargs: Mock(load_project_hours=hours_loader)
    )
    return repo, native


def test_preparation_matches_native_without_sources_or_cache(aer_sources):
    repo, native = aer_sources
    before = deepcopy(repo.sheets)
    with (
        patch("requests.sessions.Session.request", side_effect=AssertionError),
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
    ):
        assert results.prepare(projects=["AER.001"])["ok"]
    with (
        patch.object(results, "calculate", side_effect=AssertionError),
        patch.object(writes, "execute", side_effect=AssertionError),
    ):
        assert rpc.execute("getDashboardAERTYMProyecto", ("AER.001",)) == native
    assert repo.sheets == before
    assert (
        OperationalPreparation.objects.filter(kind="project_aer").count() == 3
    )


def test_filtered_records_keep_dates_and_do_not_publish(aer_sources):
    args = ("AER.001", "2026-10-01", "2026-10-23")
    expected = dashboard.entries_in_range(args[0], args[1:], hours_loader)
    assert rpc.execute("getRegistrosClockifyAERRango", args) == expected
    assert not OperationalPreparation.objects.exists()


def test_missing_schema_is_only_staged_in_job_then_really_created_on_read(
    aer_sources,
):
    repo, _ = aer_sources
    del repo.sheets[SHEET_EVALUATIONS]
    SheetSnapshot.objects.filter(name=SHEET_EVALUATIONS).delete()
    assert results.prepare(projects=["AER.001"])["ok"]
    assert SHEET_EVALUATIONS not in repo.sheets
    assert not SheetSnapshot.objects.filter(name=SHEET_EVALUATIONS).exists()
    assert rpc.execute("getDashboardAERTYMProyecto", ("AER.001",))["ok"]
    assert repo.sheets[SHEET_EVALUATIONS][0] == list(
        MANUAL_SHEETS[SHEET_EVALUATIONS]
    )
    assert SheetSnapshot.objects.filter(name=SHEET_EVALUATIONS).exists()


def test_duplicate_cleanup_keeps_the_native_source_effect(aer_sources):
    repo, _ = aer_sources
    row = deepcopy(repo.sheets[SHEET_RISKS][1])
    row[0] = "duplicate"
    repo.sheets[SHEET_RISKS].append(row)
    writes.mirror(SHEET_RISKS, repo.sheets[SHEET_RISKS])
    original_count = len(repo.sheets[SHEET_RISKS])
    results.prepare(projects=["AER.001"])
    assert len(repo.sheets[SHEET_RISKS]) == original_count
    response = rpc.execute("getRiesgosAERProyecto", ("AER.001",))
    assert response["ok"]
    assert len(repo.sheets[SHEET_RISKS]) == original_count - 1
    assert (
        SheetSnapshot.objects.get(name=SHEET_RISKS).rows
        == repo.sheets[SHEET_RISKS]
    )


def test_manual_write_updates_local_read_without_invalidating_billability(
    aer_sources, client
):
    results.prepare(projects=["AER.001"])
    with store.preparation_scope() as state:
        store.stage(
            "facturability",
            {"month": "2026-11"},
            asdict(MonthSources("2026-11", {"ok": True})),
        )
        store.publish(state, read_revision())
    revision = read_revision()
    before = store.identity(
        "project_aer", {"section": "dashboard", "project_id": "AER.001"}
    )
    response = client.post(
        "/api/v1/screens/proyectos/AER.001/planeacion-aer/guardar/",
        {
            "Actividad": "Nueva prueba",
            "Tipo": "Actividad",
            "ID_Proyecto": "OTRO",
        },
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.json()["data"]["ok"], response.json()
    assert (
        store.identity(
            "project_aer", {"section": "dashboard", "project_id": "AER.001"}
        )
        != before
    )
    actual = rpc.execute("getDashboardAERTYMProyecto", ("AER.001",))
    assert any(
        row["actividad"] == "Nueva prueba" for row in actual["plan"]["filas"]
    )
    assert read_revision() == revision
    assert not load_month_sources("2026-11").error


def test_uncertain_write_never_returns_old_local_data_and_sync_recovers(
    aer_sources, monkeypatch
):
    repo, _ = aer_sources
    before = deepcopy(SheetSnapshot.objects.get(name=SHEET_PLAN).rows)
    original_read = repo.read_values
    original_append = repo.append_row
    committed = False

    def append(name, values):
        nonlocal committed
        original_append(name, values)
        committed = True

    def read(name):
        if committed and name == SHEET_PLAN:
            raise SheetsError("readback unavailable")
        return original_read(name)

    monkeypatch.setattr(repo, "append_row", append)
    monkeypatch.setattr(repo, "read_values", read)
    count = len(repo.appended_rows)
    response = rpc.execute(
        "guardarPlaneacionAER",
        ({"ID_Proyecto": "AER.001", "Actividad": "Guardada"},),
    )
    assert not response["ok"]
    assert len(repo.appended_rows) == count + 1
    assert SheetSnapshot.objects.get(name=SHEET_PLAN).rows == before
    assert SheetSnapshot.objects.get(name=writes.PENDING).rows[SHEET_PLAN]
    assert not rpc.execute("getDashboardAERTYMProyecto", ("AER.001",))["ok"]
    monkeypatch.setattr(repo, "read_values", original_read)
    sync_sheets(repo, names=MANUAL_SHEETS)
    assert not SheetSnapshot.objects.get(name=writes.PENDING).rows
    assert rpc.execute("getDashboardAERTYMProyecto", ("AER.001",))["ok"]


def test_manual_change_during_preparation_cannot_publish(
    aer_sources, monkeypatch
):
    original = results.calculate

    def change(*args, **kwargs):
        value = original(*args, **kwargs)
        writes.mirror(SHEET_PLAN, [list(MANUAL_SHEETS[SHEET_PLAN])])
        return value

    monkeypatch.setattr(results, "calculate", change)
    with pytest.raises(ValueError, match="manuales AER cambiaron"):
        results.prepare(projects=["AER.001"])
    assert not OperationalPreparation.objects.exists()


def test_command_is_readonly_without_apply(aer_sources):
    call_command("prepare_aer_projects")
    assert not OperationalPreparation.objects.exists()


def test_db_mode_checks_permissions_and_csrf_before_source(
    aer_sources, client, enforced
):
    from apps.access.scope import AccessScope

    endpoint = "/api/v1/screens/proyectos/AER.001/planeacion-aer/guardar/"
    body = {"Actividad": "No debe guardarse"}
    with patch.object(writes, "execute", side_effect=AssertionError):
        enforced(
            "Ana",
            caps=frozenset({"view_operations"}),
            scope=AccessScope.everything(),
        )
        assert (
            client.post(
                endpoint, body, content_type="application/json"
            ).status_code
            == 403
        )
        enforced(
            "Beto",
            caps=frozenset({"edit_operations"}),
            scope=AccessScope.limited(accounts=["ACME"]),
        )
        assert (
            client.post(
                endpoint, body, content_type="application/json"
            ).status_code
            == 403
        )
        enforced(
            "Caro",
            caps=frozenset({"edit_operations"}),
            scope=AccessScope.everything(),
        )
        assert (
            Client(enforce_csrf_checks=True)
            .post(endpoint, body, content_type="application/json")
            .status_code
            == 403
        )

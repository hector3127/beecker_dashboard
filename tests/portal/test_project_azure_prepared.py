"""Native Azure projection parity, strict coverage and explicit refresh."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.azure_devops import rpc as executive
from apps.azure_devops.services.project_raid import build_project_raid
from apps.daily import ixs_rpc
from apps.daily import rpc as daily
from apps.daily.constants import DAILY_PENDING_HEADERS
from apps.daily.services import daily_sheets, ixs_raid
from apps.daily.services.daily_azure_client import DailyAzureClient
from apps.daily.services.daily_sheets import DailySheets
from apps.daily.services.ixs_panel import IxsAzure, PanelError, load_panel
from apps.datastore.models import (
    AzurePanelSnapshot,
    AzureProject,
    SheetSnapshot,
)
from apps.datastore.services import azure_panel_store, azure_store
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.models import OperationalPreparation
from apps.portal.services import azure_manual_sources as writes
from apps.portal.services import operational_results as store
from apps.portal.services import project_azure_results as results
from apps.portal.services.aer_source_actions import mirror
from apps.portal.services.azure_connection_state import ProjectState
from core.data_cache import read_revision
from core.exceptions import SheetsError
from tests.daily.fakes import MemoryCache
from tests.daily.test_ixs_parity import DATA, IxsAzureSession
from tests.portal.test_ixs_project_prepared import LiveSheets

pytestmark = pytest.mark.django_db
NOW = datetime.fromtimestamp(DATA["NOW"] / 1000, UTC)
PROJECT = "GPO.007"


@pytest.fixture
def azure_sources(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.AZURE_STORE_ENABLED = True
    settings.AZURE_DEVOPS_ORGANIZATION = DATA["ORGANIZATION"]
    settings.AZURE_DEVOPS_PAT = DATA["PAT"]
    settings.AZURE_DEVOPS_PROJECT = PROJECT
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    repo = LiveSheets(deepcopy(DATA["SHEETS"]))
    repo.sheets["Pendientes_Daily"] = [list(DAILY_PENDING_HEADERS)]
    for name in repo.sheets:
        mirror(name, repo.read_values(name))
    for i, name in enumerate([PROJECT, "RAS.001", "BIG.001"]):
        items = [
            deepcopy(DATA["WORK_ITEMS"][str(wid)])
            for wid in DATA["WIQL"][name][:750]
        ]
        raids = [
            item
            for item in items
            if item["fields"]["System.WorkItemType"]
            in {"Risk", "Issue", "Opportunity"}
        ]
        azure_store.save_project(
            name, i, (items, raids, DATA["FIELDS"]["Risk"], []), 0
        )
        azure_panel_store.save(name, len(DATA["WIQL"][name]), items)
    ProjectState().set("daily:azure:active_project", PROJECT)
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: repo)
    return repo


def native(repo, project=PROJECT):
    state = {"fail": {}, "created": {}, "next_id": 10000, "posts": []}
    return IxsAzure(
        DATA["ORGANIZATION"],
        DATA["PAT"],
        DATA["ACTIVE"],
        lambda pid: DATA["RESOLVE"].get(pid, ""),
        lambda: DailyAzureClient(
            DATA["ORGANIZATION"],
            DATA["PAT"],
            session=IxsAzureSession(state),
            sleep=lambda _: None,
        ),
        MemoryCache(),
        lambda: daily_sheets.load_progress_map(
            DailySheets(repo, repo, NOW, DATA["NOW"])
        ),
    )


def test_panel_and_raid_match_native_with_no_cache_or_network(azure_sources):
    original = native(azure_sources)
    expected_panel = load_panel(original, PROJECT, False, DATA["NOW"])
    expected_raid = ixs_raid.list_raid(original, PROJECT, False, DATA["NOW"])
    revision = read_revision()
    with (
        patch("requests.sessions.Session.request", side_effect=AssertionError),
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
    ):
        assert results.prepare(projects=[PROJECT])["ok"]
        with patch.object(results, "calculate", side_effect=AssertionError):
            assert ixs_rpc.get_ixs_panel(PROJECT) == expected_panel
            assert ixs_rpc.list_raid(PROJECT) == expected_raid
    assert read_revision() == revision
    assert (
        OperationalPreparation.objects.filter(kind="project_azure").count() == 3
    )


def test_executive_raid_uses_original_counts_and_ranking(azure_sources):
    stored = azure_store.read_raid(PROJECT)
    expected = build_project_raid(
        PROJECT,
        [PROJECT],
        PROJECT,
        lambda _: stored,
        lambda: [],
        DATA["ORGANIZATION"],
    )
    assert results.prepare(projects=[PROJECT])["ok"]
    with patch.object(results, "calculate", side_effect=AssertionError):
        assert executive.get_project_raid(PROJECT) == expected


def test_missing_full_snapshot_never_uses_truncated_or_network_data(
    azure_sources,
):
    AzurePanelSnapshot.objects.filter(project__name=PROJECT).delete()
    with patch("requests.sessions.Session.request", side_effect=AssertionError):
        for section in ["panel", "raid"]:
            value = results.read(section, PROJECT)
            assert not value["ok"]
            assert "sincronizar" in value["error"]


def test_limit_notice_and_subproject_selection_match_original(azure_sources):
    for pid in ["BIG.001", "RAS.001_CR1"]:
        expected = load_panel(native(azure_sources), pid, False, DATA["NOW"])
        assert results.read("panel", pid) == expected
    assert not results.prepare(projects=["BIG.001"])["ok"]
    assert OperationalPreparation.objects.filter(
        kind="project_azure", complete=False
    ).exists()


def test_forced_refresh_downloads_and_next_read_uses_new_payload(
    azure_sources, monkeypatch
):
    assert results.prepare(projects=[PROJECT])["ok"]
    revision = read_revision()
    billability = store.identity("facturability", {"month": "2026-11"})
    items = deepcopy(azure_panel_store.read(PROJECT)[1])
    items[0]["fields"]["System.Title"] = "Actualización confirmada"
    calls = []

    def download(client, project):
        calls.append(project)
        return len(items), items

    monkeypatch.setattr(azure_panel_store, "download", download)
    monkeypatch.setattr(timezone, "now", lambda: NOW + timedelta(seconds=1))
    result = ixs_rpc.get_ixs_panel(PROJECT, True)
    assert result["ok"]
    assert calls == [PROJECT]
    assert any(
        row["titulo"] == "Actualización confirmada"
        for row in result["allItems"]
    )
    assert results.read("panel", PROJECT) == result
    assert read_revision() == revision
    assert store.identity("facturability", {"month": "2026-11"}) == billability


@pytest.mark.parametrize("section", ["panel", "raid"])
def test_transient_refresh_retains_dated_last_complete_for_six_hours(
    azure_sources, monkeypatch, section
):
    before = deepcopy(azure_panel_store.read(PROJECT)[1])

    def fail(*args, **kwargs):
        raise PanelError("HTTP 503 temporal")

    monkeypatch.setattr(azure_panel_store, "download", fail)
    monkeypatch.setattr(DailyAzureClient, "send", fail)
    result = results.read(section, PROJECT, True)
    assert result["ok"] and "última consulta completa" in result["aviso"]
    assert azure_panel_store.read(PROJECT)[1] == before
    AzurePanelSnapshot.objects.filter(project__name=PROJECT).update(
        synced_at=NOW - timedelta(hours=7)
    )
    assert not results.read(section, PROJECT, True)["ok"]


def test_permission_error_does_not_show_old_copy(azure_sources, monkeypatch):
    def forbidden(*args, **kwargs):
        raise PanelError("HTTP 403 forbidden")

    monkeypatch.setattr(azure_panel_store, "download", forbidden)
    assert not results.read("panel", PROJECT, True)["ok"]


def test_progress_write_updates_both_panels_without_invalidating_billability(
    azure_sources,
):
    assert results.prepare(projects=[PROJECT])["ok"]
    identity = store.identity("facturability", {"month": "2026-11"})
    revision = read_revision()
    assert daily.save_work_item_progress(101, "devConstruido", 77)["ok"]
    actual = results.read("panel", PROJECT)
    expected = load_panel(native(azure_sources), PROJECT, False, DATA["NOW"])
    assert actual == expected
    assert store.identity("facturability", {"month": "2026-11"}) == identity
    assert read_revision() == revision


def test_uncertain_progress_write_blocks_old_projection_until_source_sync(
    azure_sources, monkeypatch
):
    repo = azure_sources
    original_read, append = repo.read_values, repo.append_row
    committed = False

    def write(*args):
        nonlocal committed
        append(*args)
        committed = True

    def read(name):
        if committed and name == "WorkItems_Avance":
            raise SheetsError("readback failed")
        return original_read(name)

    monkeypatch.setattr(repo, "append_row", write)
    monkeypatch.setattr(repo, "read_values", read)
    assert not daily.save_work_item_progress(99001, "devConstruido", 40)["ok"]
    assert not results.read("panel", PROJECT)["ok"]
    monkeypatch.setattr(repo, "read_values", original_read)
    sync_sheets(repo, names=["WorkItems_Avance"])
    assert results.read("panel", PROJECT)["ok"]


def test_progress_schema_ensure_staged_in_job_and_preserved_on_get(
    azure_sources,
):
    repo = azure_sources
    del repo.sheets["WorkItems_Avance"]
    SheetSnapshot.objects.filter(name="WorkItems_Avance").delete()
    assert results.prepare(projects=[PROJECT])["ok"]
    assert "WorkItems_Avance" not in repo.sheets
    assert results.read("panel", PROJECT)["ok"]
    assert SheetSnapshot.objects.filter(name="WorkItems_Avance").exists()


def test_connection_selection_is_persistent_not_cached(azure_sources, settings):
    settings.AZURE_DEVOPS_PROJECT = "default"
    before = store.identity("project_azure")
    with patch("django.core.cache.cache.get", side_effect=AssertionError):
        assert daily.build_store().active_project() == PROJECT
        daily.build_store().set_active_project("RAS.001")
        assert daily.build_store().active_project() == "RAS.001"
        assert store.identity("project_azure") != before
        daily.build_store().clear_active_project()
        assert daily.build_store().active_project() == "default"


def test_preparation_rejects_changed_progress(azure_sources, monkeypatch):
    calculate = results.calculate

    def change(*args, **kwargs):
        value = calculate(*args, **kwargs)
        mirror("WorkItems_Avance", [["ID_WorkItem"]])
        return value

    monkeypatch.setattr(results, "calculate", change)
    with pytest.raises(ValueError, match="fuentes Azure cambiaron"):
        results.prepare(projects=[PROJECT])
    assert not OperationalPreparation.objects.exists()


def test_successful_raid_creation_invalidates_stale_db_data_without_cache(
    azure_sources, monkeypatch
):
    monkeypatch.setattr(
        ixs_raid, "create_raid_record", lambda *args: {"ok": True, "id": 999}
    )
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
        patch("django.core.cache.cache.delete", side_effect=AssertionError),
    ):
        assert ixs_rpc.create_raid_record(PROJECT, "Risk", {})["ok"]
    assert not AzurePanelSnapshot.objects.filter(project__name=PROJECT).exists()
    assert not AzureProject.objects.get(name=PROJECT).risk_fields_ok
    assert not results.read("raid", PROJECT)["ok"]


def test_command_readonly_by_default(azure_sources):
    call_command("prepare_project_azure")
    assert not OperationalPreparation.objects.exists()


def test_pending_daily_crud_updates_executive_count_immediately(azure_sources):
    before = results.read("executive_raid", PROJECT)["totalPendientes"]
    assert daily.add_daily_pending(
        "Validar acceso", PROJECT, "Ana", "Alta", "2026-11-30"
    )["ok"]
    assert (
        results.read("executive_raid", PROJECT)["totalPendientes"] == before + 1
    )
    values = azure_sources.read_as_objects("Pendientes_Daily")
    row = next(row for row in values if row["Descripcion"] == "Validar acceso")
    assert daily.update_daily_pending(row["ID"], "Completado")["ok"]
    assert results.read("executive_raid", PROJECT)["totalPendientes"] == before
    assert daily.delete_daily_pending(row["ID"])["ok"]


def test_incomplete_forced_batch_preserves_previous_snapshot(
    azure_sources, monkeypatch
):
    snapshot, items = azure_panel_store.read(PROJECT)
    before = (snapshot.synced_at, deepcopy(items))
    monkeypatch.setattr(
        azure_panel_store, "download", lambda *args: (len(items), items[:-1])
    )
    assert not results.read("panel", PROJECT, True)["ok"]
    snapshot, items = azure_panel_store.read(PROJECT)
    assert (snapshot.synced_at, items) == before


def test_api_permissions_and_csrf_precede_db_or_source(
    azure_sources, client, enforced
):
    from django.test import Client

    from apps.access.scope import AccessScope

    with (
        patch.object(results, "read", side_effect=AssertionError),
        patch.object(writes, "execute", side_effect=AssertionError),
    ):
        enforced(
            "Limitado",
            caps=frozenset({"view_operations", "edit_operations"}),
            scope=AccessScope.limited(accounts=["ACME"]),
        )
        assert (
            client.get(
                f"/api/v1/screens/proyectos/{PROJECT}/azure/"
            ).status_code
            == 403
        )
        assert (
            client.get(
                f"/api/v1/screens/proyectos/{PROJECT}/raid-registro/"
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/screens/work-items/101/avance/",
                {"campo": "qa", "valor": True},
                content_type="application/json",
            ).status_code
            == 403
        )
        enforced(
            "Editor", caps=frozenset({"view_operations", "edit_operations"})
        )
        assert (
            Client(enforce_csrf_checks=True)
            .post(
                "/api/v1/screens/work-items/101/avance/",
                {},
                content_type="application/json",
            )
            .status_code
            == 403
        )

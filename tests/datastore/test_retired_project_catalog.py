"""Retired input cannot change ownership or archived classification."""

from unittest.mock import Mock

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.datastore.models import (
    Client,
    ClockifyCatalog,
    ClockifyProjectRecord,
    Project,
    SheetSnapshot,
)
from apps.datastore.services.catalogs import build_catalogs
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.services.capture_repository import CaptureRepository
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.investment_accounts import investment_projects
from core.sheets.project_classification_archive import ARCHIVE_NAME
from core.sheets.store_read_cache import STORED_SHEETS, StoredSheetReadCache

pytestmark = pytest.mark.django_db


def setup_sources(settings):
    settings.CLOCKIFY_STORE_ENABLED = True
    settings.CLOCKIFY_WORKSPACE_ID = "workspace"
    client = Client.objects.create(
        name="Femsa Salud Ecuador", key="femsa salud ecuador"
    )
    old = Client.objects.create(name="FEMSA Ecuador", key="femsa ecuador")
    Project.objects.create(
        internal_id="FCM.000",
        base_id="FCM.000",
        client=old,
        sources=["CatalagoProyectos"],
    )
    catalog = ClockifyCatalog.objects.create(
        workspace_id="workspace", synced_at=timezone.now()
    )
    ClockifyProjectRecord.objects.create(
        catalog=catalog,
        external_id="exact-clockify-id",
        name="FCM.000",
        position=0,
    )
    values = {
        "Proyectos": [
            ["ID_Proyecto", "Nombre", "Cliente", "Servicio"],
            ["FCM.001", "Conciliación", client.name, "RaaS"],
        ],
        "DataRevenue": [
            ["Status", "Cliente", "Oportunidad", "Service Type", "Project ID"],
            ["Confirmed", client.name, "Op", "RaaS", "RAAS.FCM.001"],
        ],
        "CatalagoProyectos": [
            ["Cliente", "Operaciones", "Tipo de Proyecto", "ID_Proyecto"],
            ["FEMSA Ecuador", "Laboratorio", "No Facturable", "FCM.000"],
        ],
        "__sheet_ids__": {
            "Proyectos": 1,
            "DataRevenue": 2,
            "CatalagoProyectos": 3,
        },
    }
    for name, rows in values.items():
        SheetSnapshot.objects.create(
            name=name, rows=rows, row_count=len(rows), synced_at=timezone.now()
        )
    return values


def test_retirement_preserves_archive_and_links_from_current_sources(
    settings,
    monkeypatch,
):
    values = setup_sources(settings)
    call_command("retire_project_catalog")
    assert (
        Project.objects.get(internal_id="FCM.000").client.name
        == "Femsa Salud Ecuador"
    )
    archive = SheetSnapshot.objects.get(name=ARCHIVE_NAME)
    assert archive.rows == values["CatalagoProyectos"]
    old = SheetSnapshot.objects.get(name="CatalagoProyectos")
    assert old.rows == values["CatalagoProyectos"]
    old.rows = [["Unrelated changed source"]]
    old.save(update_fields=["rows"])
    cache = StoredSheetReadCache("book", 0)
    assert cache.get_values("CatalagoProyectos") == archive.rows
    assert cache.get_sheet_ids()["CatalogoProyectos"] == -1
    assert LocalSheets().read_values("CatalogoProyectos") == archive.rows
    external = Mock()
    external.list_sheet_names.return_value = ["CatalagoProyectos", "Proyectos"]
    monkeypatch.setattr(
        "apps.portal.services.capture_storage.load_all", lambda: {}
    )
    captured = CaptureRepository(lambda: external)
    assert captured.read_values("CatalagoProyectos") == archive.rows
    assert captured.sheet_exists("CatalogoProyectos")
    assert "CatalogoProyectos" in captured.list_sheet_names()
    captured.prefetch(["CatalagoProyectos", ARCHIVE_NAME])
    external.read_values.assert_not_called()
    external.prefetch.assert_not_called()
    call_command("retire_project_catalog")
    archive.refresh_from_db()
    assert archive.rows == values["CatalagoProyectos"]


def test_sync_never_requests_the_retired_tab_or_archive():
    reader = Mock()
    assert "CatalagoProyectos" not in STORED_SHEETS
    assert (
        sync_sheets(
            reader, ["CatalagoProyectos", "CatalogoProyectos", ARCHIVE_NAME]
        )
        == []
    )
    reader.sheet_ids.assert_not_called()
    reader.read_values.assert_not_called()


def test_current_sources_are_unique_and_retired_catalog_cannot_override_them(
    settings,
):
    values = setup_sources(settings)
    reader = LocalSheets()
    resolved = investment_projects(reader, ["FCM.000"])
    assert resolved["fcm.000"]["accounts"] == {"Femsa Salud Ecuador"}
    reader.rows["Proyectos"].append(
        ["FCM.002", "Different", "Another account", "RaaS"]
    )
    assert "fcm.000" not in investment_projects(reader, ["FCM.000"])
    values["CatalagoProyectos"][1][0] = "Wrong owner"
    build_catalogs(values)
    assert (
        Project.objects.get(internal_id="FCM.001").client.name
        == "Femsa Salud Ecuador"
    )
    assert (
        Project.objects.get(internal_id="FCM.000").client.name
        == "Femsa Salud Ecuador"
    )

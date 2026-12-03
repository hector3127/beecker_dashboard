"""Lossless cutover, native parity and atomic database writes."""

from copy import deepcopy
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.aer import rpc as aer_rpc
from apps.aer.services.manual_store import AerStore
from apps.daily.services.ixs_functions import (
    SHEET_FUNCTIONS,
    call_action,
    fill_args,
)
from apps.daily.services.ixs_store import IxsStore, run_safely
from apps.datastore.models import SheetSnapshot
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.models import (
    AiArtifact,
    CaptureChange,
    CaptureCollection,
    ProjectCapture,
)
from apps.portal.services import capture_storage as storage
from apps.portal.services.capture_actor import CaptureActorMiddleware
from apps.portal.services.capture_repository import CaptureRepository, execute
from apps.portal.services.capture_schema import COLLECTIONS
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.operational_results import identity
from core.data_cache import read_revision
from core.exceptions import DashboardError
from tests.aer.test_aer_parity import (
    DATA as AER_DATA,
)
from tests.aer.test_aer_parity import (
    NOW as AER_NOW,
)
from tests.aer.test_aer_parity import (
    SheetsLikeRepository,
    hours_loader,
    initial_value,
)
from tests.daily.test_ixs_sheets_parity import DATA as IXS_DATA
from tests.daily.test_ixs_sheets_parity import NOW as IXS_NOW
from tests.fakes import InMemorySheetRepository

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(
        "requests.sessions.Session.request",
        Mock(side_effect=AssertionError("HTTP")),
    )
    monkeypatch.setattr(
        "httplib2.Http.request", Mock(side_effect=AssertionError("Google"))
    )


def snapshot(name, rows):
    SheetSnapshot.objects.update_or_create(
        name=name, defaults={"rows": rows, "synced_at": timezone.now()}
    )


def cutover(settings, rows=None):
    for name, values in (rows or {}).items():
        snapshot(name, values)
    storage.import_snapshots(apply=True)
    settings.PROJECT_CAPTURES_DATABASE_ENABLED = True


@pytest.mark.parametrize("name", COLLECTIONS)
def test_every_collection_imports_exact_values_once_without_losing_duplicates(
    name, settings
):
    original = [
        ["UID", "ID_Proyecto", "DatosJSON", "Extra"],
        ["same", "P1", '{"x":1}', 0, "trailing"],
        ["same", "P2", "", False],
        [],
        ["", None, 1.25],
    ]
    cutover(settings, {name: original})
    assert storage.load_all()[name] == original
    assert storage.record_model(name).objects.count() == 4
    assert list(
        storage.record_model(name)
        .objects.filter(uid="same")
        .values_list("project_id", flat=True)
    ) == ["P1", "P2"]
    previous = list(
        storage.record_model(name).objects.values_list("pk", flat=True)
    )
    snapshot(name, [["Changed in Sheets"], ["must not overwrite"]])
    storage.import_snapshots(apply=True)
    assert storage.load_all()[name] == original
    assert (
        list(storage.record_model(name).objects.values_list("pk", flat=True))
        == previous
    )


def test_preview_is_readonly_and_missing_known_source_blocks_cutover():
    snapshot("__sheet_ids__", {"IXS_IA_Minutas": 2})
    with pytest.raises(DashboardError, match="copia inicial"):
        storage.import_snapshots(apply=True)
    assert not CaptureCollection.objects.exists()
    snapshot("IXS_IA_Minutas", [["UID", "Proyecto"]])
    call_command("import_project_captures", stdout=StringIO())
    assert not CaptureCollection.objects.exists()


def test_uncertain_previous_sheet_write_is_not_silently_imported():
    snapshot("__ai_sources_pending__", {"IXS_IA_Minutas": True})
    with pytest.raises(DashboardError, match="últimas escrituras"):
        storage.import_snapshots(apply=True)
    assert not CaptureCollection.objects.exists()


def test_failed_later_collection_rolls_back_the_entire_import():
    snapshot("Proyectos", [["ID"], ["external"]])
    snapshot("AER_IA_Analisis", {"invalid": "shape"})
    with pytest.raises(DashboardError, match="filas válidas"):
        storage.import_snapshots(apply=True)
    assert not CaptureCollection.objects.exists()
    assert not ProjectCapture.objects.exists()


def test_records_keep_identity_when_an_earlier_row_is_deleted(settings):
    name = "IXS_Acciones"
    cutover(
        settings, {name: [["UID", "ID_Proyecto"], ["a", "P1"], ["b", "P2"]]}
    )
    pk = ProjectCapture.objects.get(uid="b").pk
    repo = CaptureRepository()
    repo.delete_row(name, 2)
    assert ProjectCapture.objects.get(uid="b").pk == pk
    assert ProjectCapture.objects.get(uid="b").position == 2
    deleted = CaptureChange.objects.get(operation="delete")
    assert deleted.before == ["a", "P1"]
    assert deleted.after is None


def test_stale_writer_cannot_overwrite_a_committed_edit(settings):
    name = "IXS_Acciones"
    cutover(settings, {name: [["UID", "ID_Proyecto"], ["a", "P1"]]})
    first, stale = CaptureRepository(), CaptureRepository()
    first.write_cell(name, 2, 2, "new")
    with pytest.raises(DashboardError, match="volv|vuelve"):
        stale.write_cell(name, 2, 2, "lost")
    assert CaptureRepository().read_values(name)[1] == ["a", "new"]


@pytest.mark.parametrize("raise_error", [False, True])
def test_native_batch_failure_rolls_back_records_and_audit(
    settings, raise_error
):
    name = "IXS_Acciones"
    cutover(settings, {name: [["UID", "ID_Proyecto"]]})
    before = CaptureChange.objects.count()

    def action():
        repo = CaptureRepository()
        repo.append_row(name, ["new", "P1"])
        if raise_error:
            raise DashboardError("stop")
        return {"ok": False, "error": "validation"}

    if raise_error:
        with pytest.raises(DashboardError):
            execute(action)
    else:
        assert not execute(action)["ok"]
    assert not ProjectCapture.objects.exists()
    assert CaptureChange.objects.count() == before
    assert CaptureCollection.objects.get(pk=name).revision == 0


def test_local_writes_invalidate_projections_without_mutating_financial_inputs(
    settings,
):
    cutover(settings, {"IXS_Acciones": [["UID", "ID_Proyecto"]]})
    before = identity("project_ixs", {"project_id": "P1"})
    generation = read_revision()
    CaptureRepository().append_row("IXS_Acciones", ["a", "P1"])
    assert identity("project_ixs", {"project_id": "P1"}) != before
    assert generation == read_revision()
    assert SheetSnapshot.objects.get(name="IXS_Acciones").rows == [
        ["UID", "ID_Proyecto"]
    ]


def test_google_sync_never_downloads_or_replaces_owned_collections(settings):
    cutover(settings, {"IXS_Acciones": [["UID"], ["a"]]})
    repo = CaptureRepository()
    repo.append_row("IXS_Acciones", ["b"])
    source = Mock(
        sheet_ids=Mock(return_value={"IXS_Acciones": 1, "DataRevenue": 2}),
        sheet_exists=Mock(return_value=True),
        read_values=Mock(return_value=[["Project ID"], ["P1"]]),
    )
    assert sync_sheets(source, names=["IXS_Acciones", "DataRevenue"]) == [
        "DataRevenue"
    ]
    source.read_values.assert_called_once_with("DataRevenue")
    assert CaptureRepository().read_values("IXS_Acciones") == [
        ["UID"],
        ["a"],
        ["b"],
    ]
    assert LocalSheets().read_values("IXS_Acciones") == [["UID"], ["a"], ["b"]]


def test_factory_does_not_require_google_credentials_for_owned_records(
    settings, monkeypatch
):
    from core.sheets import factory

    cutover(settings, {"IXS_Acciones": [["UID"], ["a"]]})
    settings.GOOGLE_SPREADSHEET_ID = ""
    monkeypatch.setattr(
        factory, "get_credentials", Mock(side_effect=AssertionError)
    )
    repository = factory.build_sheet_repository()
    repository.append_row("IXS_Acciones", ["b"])
    assert len(repository.read_values("IXS_Acciones")) == 3


def test_audit_actor_is_scoped_and_has_no_session_or_token(settings):
    cutover(settings, {"IXS_Acciones": [["UID"]]})

    def write(request):
        CaptureRepository().append_row("IXS_Acciones", ["a"])
        return "ok"

    middleware = CaptureActorMiddleware(write)
    assert (
        middleware(
            SimpleNamespace(user=SimpleNamespace(pk=15, is_authenticated=True))
        )
        == "ok"
    )
    assert (
        CaptureChange.objects.filter(
            actor="user:15", operation="append"
        ).count()
        == 1
    )


def test_all_native_aer_operations_match_with_database_records(
    settings, monkeypatch
):
    original = SheetsLikeRepository(
        {
            name: [[initial_value(v) for v in row] for row in rows]
            for name, rows in AER_DATA["SHEETS"].items()
        }
    )
    cutover(settings, deepcopy(original.sheets))
    local = CaptureRepository(
        InMemorySheetRepository(deepcopy(original.sheets))
    )
    native_counter, db_counter = iter(range(1, 1000)), iter(range(1, 1000))
    native = AerStore(
        original,
        original,
        AER_NOW,
        new_uid=lambda: f"uuid-{next(native_counter)}",
    )
    database = AerStore(
        local, local, AER_NOW, new_uid=lambda: f"uuid-{next(db_counter)}"
    )
    monkeypatch.setattr(aer_rpc, "build_hours", lambda store: hours_loader)
    for name, args in AER_DATA["OPERATIONS"]:
        count, action = aer_rpc.FUNCTIONS[name]
        values = fill_args(tuple(args), count)
        expected = run_safely(
            lambda action=action, values=values: action(
                native, deepcopy(values)
            )
        )
        actual = run_safely(
            lambda action=action, values=values: action(
                database, deepcopy(values)
            )
        )
        assert actual == expected, name
    for name in COLLECTIONS:
        if name in original.sheets:
            assert local.read_values(name) == original.sheets[name], name


def test_native_ixs_actions_contacts_documents_and_plans_match(settings):
    original = InMemorySheetRepository(deepcopy(IXS_DATA["SHEETS"]))
    cutover(settings, deepcopy(original.sheets))
    local = CaptureRepository(
        InMemorySheetRepository(deepcopy(original.sheets))
    )
    native_counter, db_counter = iter(range(1, 1000)), iter(range(1, 1000))
    native = IxsStore(
        original,
        original,
        IXS_NOW,
        new_uid=lambda: f"uuid-{next(native_counter)}",
    )
    database = IxsStore(
        local, local, IXS_NOW, new_uid=lambda: f"uuid-{next(db_counter)}"
    )
    for name, args in IXS_DATA["OPERATIONS"]:
        if "Recursos" in name:
            continue
        expected = run_safely(
            lambda name=name, args=args: call_action(
                SHEET_FUNCTIONS[name], native, deepcopy(tuple(args))
            )
        )
        actual = run_safely(
            lambda name=name, args=args: call_action(
                SHEET_FUNCTIONS[name], database, deepcopy(tuple(args))
            )
        )
        assert actual == expected, name


def test_ai_minute_and_drive_configuration_roundtrip_without_google(
    settings, monkeypatch
):
    from apps.daily import ai_rpc
    from apps.daily.services import ixs_ai, ixs_drive

    cutover(
        settings,
        {
            "IXS_IA_Minutas": [list(ixs_ai.MINUTES_HEADERS)],
            "IXS_IA_Carpetas": [list(ixs_drive.HEADERS)],
        },
    )
    store = ai_rpc.build_ixs_store()
    assert isinstance(store.reader, CaptureRepository)
    store.writer.append_row(
        "IXS_IA_Minutas",
        ["a", "P1", "2026-11-30", "Daily", "Contenido", "2026-11-30"],
    )
    store.writer.append_row(
        "IXS_IA_Carpetas", ["P1", "folder-123", "2026-11-30"]
    )
    assert AiArtifact.objects.filter(project_id="P1").count() == 2
    assert (
        len(ai_rpc.build_ixs_store().reader.read_values("IXS_IA_Minutas")) == 2
    )


def test_project_actions_api_uses_db_and_keeps_project_delete_scope(
    settings, client
):
    cutover(settings, deepcopy(IXS_DATA["SHEETS"]))
    settings.OPERATIONAL_PREPARED_ENABLED = True
    path = "/api/v1/screens/proyectos/GPO.007/acciones/"
    saved = client.post(
        path + "guardar/",
        {
            "servicio": "ixs",
            "ID_Proyecto": "OTHER",
            "Accion": "Local action",
        },
        content_type="application/json",
    )
    assert saved.status_code == 200 and saved.json()["data"]["ok"]
    uid = saved.json()["data"]["uid"]
    assert ProjectCapture.objects.get(uid=uid).project_id == "GPO.007"
    foreign = client.post(
        "/api/v1/screens/proyectos/OTHER/acciones/eliminar/",
        {"servicio": "ixs", "uid": uid},
        content_type="application/json",
    )
    assert not foreign.json()["data"]["ok"]
    assert ProjectCapture.objects.filter(uid=uid).exists()
    response = client.post(
        path + "eliminar/",
        {"servicio": "ixs", "uid": uid},
        content_type="application/json",
    )
    assert response.json()["data"]["ok"]
    assert not ProjectCapture.objects.filter(uid=uid).exists()


def test_project_plan_api_saves_locally_and_reads_after_restart(
    settings, client
):
    cutover(settings, deepcopy(IXS_DATA["SHEETS"]))
    settings.OPERATIONAL_PREPARED_ENABLED = True
    path = "/api/v1/screens/proyectos/GPO.007/planeacion/"
    saved = client.post(
        path + "compromiso/guardar/",
        {
            "idProyecto": "OTHER",
            "actividad": "Local plan",
            "fecha": "2026-12-01",
        },
        content_type="application/json",
    )
    assert saved.status_code == 200 and saved.json()["data"]["ok"]
    response = client.get(path)
    assert response.status_code == 200
    assert any(
        r.get("actividad") == "Local plan"
        for r in response.json()["data"]["compromisos"]
    )


def test_database_mode_still_requires_permissions_scope_and_csrf(
    settings, client, enforced
):
    from django.test import Client

    from apps.access.scope import AccessScope

    cutover(settings, deepcopy(IXS_DATA["SHEETS"]))
    settings.OPERATIONAL_PREPARED_ENABLED = True
    url = "/api/v1/screens/proyectos/GPO.007/planeacion/compromiso/guardar/"
    before = CaptureChange.objects.count()
    enforced("Reader", caps=frozenset({"view_operations"}))
    assert (
        client.post(url, {}, content_type="application/json").status_code == 403
    )
    enforced(
        "Limited",
        caps=frozenset({"edit_operations"}),
        scope=AccessScope.limited(accounts=["Other"]),
    )
    assert (
        client.post(url, {}, content_type="application/json").status_code == 403
    )
    enforced("Editor", caps=frozenset({"edit_operations"}))
    assert (
        Client(enforce_csrf_checks=True)
        .post(url, {}, content_type="application/json")
        .status_code
        == 403
    )
    assert CaptureChange.objects.count() == before


def test_nonmigrated_sources_keep_their_external_reader_and_writer(settings):
    cutover(settings)
    external = InMemorySheetRepository({"DataRevenue": [["ID"], ["P1"]]})
    repository = CaptureRepository(external)
    repository.append_row("DataRevenue", ["P2"])
    assert external.read_values("DataRevenue") == [["ID"], ["P1"], ["P2"]]
    assert not ProjectCapture.objects.exists()


def test_changed_collection_fences_prepared_result_publication(settings):
    from apps.portal.services import operational_results as store

    cutover(settings, {"IXS_Acciones": [["UID"]]})
    with store.preparation_scope() as state:
        store.stage("project_ixs", {}, {"ok": True})
        CaptureRepository().append_row("IXS_Acciones", ["new"])
        with pytest.raises(ValueError, match="inputs changed"):
            store.publish(state, read_revision())


def test_minute_edits_do_not_invalidate_billability_or_operational_consumption(
    settings,
):
    cutover(settings, {"IXS_IA_Minutas": [["UID", "Proyecto"]]})
    previous = {
        kind: identity(kind, {"month": "2026-11"})
        for kind in ("facturability", "capacity", "eva3", "executive_summary")
    }
    CaptureRepository().append_row("IXS_IA_Minutas", ["new", "P1"])
    assert previous == {
        kind: identity(kind, {"month": "2026-11"}) for kind in previous
    }


def test_historical_project_sheet_import_cannot_overwrite_owned_captures(
    settings,
):
    from apps.datastore.services.project_sheets import sync_project_sheets

    cutover(settings, {"IXS_Acciones": [["UID"], ["a"]]})
    remote = Mock()
    with pytest.raises(DashboardError, match="administran en la base"):
        sync_project_sheets(remote, ["IXS_Acciones"])
    remote.read_values.assert_not_called()


def test_schema_repair_keeps_existing_body_and_reindexes_identity(settings):
    name = "AER_IA_Resumenes"
    cutover(settings, {name: [[], ["uid", "P1", "Existing"]]})
    record = AiArtifact.objects.get()
    repo = CaptureRepository()
    assert repo.ensure_sheet(name, ["UID", "ID_Proyecto", "Contenido"])
    record.refresh_from_db()
    assert record.cells == ["uid", "P1", "Existing"]
    assert record.uid == "uid" and record.project_id == "P1"
    assert repo.read_values(name)[1] == record.cells

"""Native IXS parity, source effects and consistent local read-back."""

from copy import deepcopy
from datetime import datetime
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.test import Client
from django.utils import timezone

from apps.daily import ixs_rpc
from apps.daily.services import bee_com, ixs_client, ixs_planning
from apps.daily.services.ixs_functions import SHEET_FUNCTIONS, call_action
from apps.daily.services.ixs_store import IxsStore, run_safely
from apps.datastore.models import SheetSnapshot
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.models import OperationalPreparation
from apps.portal.services import ixs_project_results as results
from apps.portal.services import ixs_source_actions as writes
from apps.portal.services import operational_results as store
from apps.portal.services.aer_source_actions import mirror
from core.data_cache import read_revision
from core.exceptions import DashboardError, SheetsError
from core.sheets.store_read_cache import read_snapshot
from core.utils.dates import to_local_naive
from tests.daily.test_ixs_sheets_parity import DATA, NOW
from tests.fakes import InMemorySheetRepository

pytestmark = pytest.mark.django_db
PROJECT = "GPO.007"


class LiveSheets(InMemorySheetRepository):
    """Include actual repository header and numeric date read semantics."""

    def sheet_ids(self):
        return {name: i for i, name in enumerate(self.sheets)}

    def ensure_sheet(self, name, headers):
        created = super().ensure_sheet(name, headers)
        rows = self.sheets[name]
        if not rows or not rows[0] or rows[0][0] in ("", None):
            if rows:
                rows[0] = list(headers)
            else:
                rows.append(list(headers))
        return created

    def read_values(self, name):
        def value(cell):
            if isinstance(cell, datetime):
                return (
                    to_local_naive(cell) - datetime(1899, 12, 30)
                ).total_seconds() / 86400
            return cell

        return [
            [value(cell) for cell in row] for row in super().read_values(name)
        ]


@pytest.fixture
def ixs_sources(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    repo = LiveSheets(deepcopy(DATA["SHEETS"]))
    native = IxsStore(repo, repo, NOW)
    ixs_planning.read_resources(native, PROJECT)
    ixs_planning.read_plan(native, PROJECT)
    bee_com.list_communications(native)
    for name in repo.sheets:
        mirror(name, repo.read_values(name))
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: repo)
    return repo


def test_prepared_tabs_match_native_without_cache_or_sources(ixs_sources):
    repo = ixs_sources
    before = deepcopy(repo.sheets)
    expected = {
        section: run_safely(
            lambda name=name, section=section: call_action(
                SHEET_FUNCTIONS[name],
                IxsStore(repo, repo, NOW),
                () if section == "communications" else (PROJECT,),
            )
        )
        for section, name in results.FUNCTIONS.items()
    }
    with (
        patch("requests.sessions.Session.request", side_effect=AssertionError),
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
    ):
        assert results.prepare(projects=[PROJECT])["ok"]
    with (
        patch.object(results, "calculate", side_effect=AssertionError),
        patch.object(writes, "execute", side_effect=AssertionError),
    ):
        for name, section in results.READS.items():
            assert ixs_rpc.execute_sheet(name, (PROJECT,)) == expected[section]
    assert repo.sheets == before
    assert (
        OperationalPreparation.objects.filter(kind="project_ixs").count() == 5
    )


def test_native_operation_sequence_and_actual_rows_match(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    original = LiveSheets(deepcopy(DATA["SHEETS"]))
    actual = LiveSheets(deepcopy(DATA["SHEETS"]))
    for name in actual.sheets:
        mirror(name, actual.read_values(name))
    original_ids, actual_ids = iter(range(1, 1000)), iter(range(1, 1000))
    native = IxsStore(
        original, original, NOW, lambda: f"uuid-{next(original_ids)}"
    )
    monkeypatch.setattr(
        writes, "build_sheet_repository", lambda **kwargs: actual
    )
    monkeypatch.setattr(
        writes,
        "IxsStore",
        lambda r, w, now: IxsStore(
            r,
            w,
            now,
            lambda: f"uuid-{next(actual_ids)}",
        ),
    )
    revision = read_revision()
    for name, args in DATA["OPERATIONS"]:
        expected = run_safely(
            lambda name=name, args=args: call_action(
                SHEET_FUNCTIONS[name], native, tuple(args)
            )
        )
        assert ixs_rpc.execute_sheet(name, tuple(args)) == expected, (
            name,
            args,
        )
    assert actual.sheets == original.sheets
    for name in writes.MANUAL_SHEETS:
        if name in actual.sheets:
            assert SheetSnapshot.objects.get(
                name=name
            ).rows == actual.read_values(name)
        else:
            assert not SheetSnapshot.objects.filter(name=name).exists()
    assert read_revision() == revision


def test_resource_migration_is_staged_then_really_applied(ixs_sources):
    repo = ixs_sources
    legacy = ixs_planning.OLD_RESOURCES_SHEET
    repo.sheets[legacy] = [
        ["Proyecto", "Nombre", "Rol", "Horas", "Activo"],
        [PROJECT, "Nueva persona", "QA", 17, False],
    ]
    mirror(legacy, repo.read_values(legacy))
    before = deepcopy(repo.sheets)
    assert results.prepare(projects=[PROJECT])["ok"]
    assert repo.sheets == before
    response = ixs_rpc.execute_sheet("ixsRecursosLeer", (PROJECT,))
    assert any(
        row["nombre"] == "Nueva persona" and not row["activo"]
        for row in response["filas"]
    )
    assert legacy not in repo.sheets
    assert not SheetSnapshot.objects.filter(name=legacy).exists()
    assert SheetSnapshot.objects.get(name="Recursos").rows == repo.read_values(
        "Recursos"
    )


def test_missing_plan_and_communication_schema_are_not_created_in_job(
    ixs_sources,
):
    repo = ixs_sources
    for name in [ixs_planning.PLAN_SHEET, bee_com.SHEET]:
        del repo.sheets[name]
        SheetSnapshot.objects.filter(name=name).delete()
    assert results.prepare(projects=[PROJECT])["ok"]
    for section, name in [
        ("plan", ixs_planning.PLAN_SHEET),
        ("communications", bee_com.SHEET),
    ]:
        assert name not in repo.sheets
        assert results.read(section, (PROJECT,))["ok"]
        assert SheetSnapshot.objects.get(name=name).rows == repo.read_values(
            name
        )


@pytest.mark.parametrize("kind", ["vacacion", "compromiso"])
def test_plan_api_save_read_and_delete_with_exact_route_id(
    ixs_sources, client, kind
):
    body = {
        "idProyecto": "OTHER",
        "actividad": "Prueba",
        "fecha": "2026-11-30",
        "recurso": "Ana",
        "inicio": "2026-12-01",
        "fin": "2026-12-02",
    }
    root = f"/api/v1/screens/proyectos/{PROJECT}/planeacion/"
    assert results.prepare(projects=[PROJECT])["ok"]
    saved = client.post(
        root + kind + "/guardar/", body, content_type="application/json"
    )
    assert saved.status_code == 200 and saved.json()["data"]["ok"]
    key = "vacaciones" if kind == "vacacion" else "compromisos"
    rows = client.get(root).json()["data"][key]
    item = next(
        row
        for row in rows
        if row.get("actividad") == "Prueba" or row.get("inicio") == "2026-12-01"
    )
    deleted = client.post(
        root + kind + "/eliminar/",
        {"uid": item["uid"]},
        content_type="application/json",
    )
    assert deleted.json()["data"]["ok"]
    assert not any(
        row["uid"] == item["uid"]
        for row in client.get(root).json()["data"][key]
    )


def test_resource_save_invalidates_dependents_but_keeps_billability(
    ixs_sources, client
):
    kinds = ["project_aer", "project_base", "portfolio", "executive_summary"]
    before = {kind: store.identity(kind) for kind in kinds}
    billability = store.identity("facturability", {"month": "2026-11"})
    rev = read_revision()
    response = client.post(
        f"/api/v1/screens/proyectos/{PROJECT}/recursos/guardar/",
        {
            "idProyecto": "OTHER",
            "nombre": "Ana López",
            "rol": "QA",
            "horasEstimadas": 12,
        },
        content_type="application/json",
    )
    assert response.json()["data"]["ok"]
    assert all(store.identity(kind) != before[kind] for kind in kinds)
    assert store.identity("facturability", {"month": "2026-11"}) == billability
    assert read_revision() == rev
    assert any(
        row["horasEstimadas"] == 12 for row in response.json()["data"]["filas"]
    )


def test_partial_resource_write_blocks_stale_reads_until_sync(
    ixs_sources, monkeypatch
):
    repo = ixs_sources
    before = deepcopy(SheetSnapshot.objects.get(name="Recursos").rows)
    actual_write, actual_read = repo.write_cell, repo.read_values
    writes_count = 0

    def write(*args):
        nonlocal writes_count
        writes_count += 1
        if writes_count == 2:
            raise SheetsError("Source failed midway")
        return actual_write(*args)

    def read(name):
        if writes_count and name == "Recursos":
            raise SheetsError("Cannot confirm")
        return actual_read(name)

    monkeypatch.setattr(repo, "write_cell", write)
    monkeypatch.setattr(repo, "read_values", read)
    result = ixs_rpc.execute_sheet(
        "ixsRecursosGuardar",
        (
            {
                "idProyecto": PROJECT,
                "nombre": "Ana López",
                "rol": "QA",
                "horasEstimadas": 12,
            },
        ),
    )
    assert not result["ok"]
    assert SheetSnapshot.objects.get(name="Recursos").rows == before
    assert not ixs_rpc.execute_sheet("ixsRecursosLeer", (PROJECT,))["ok"]
    with pytest.raises(DashboardError):
        read_snapshot("Recursos")
    with pytest.raises(DashboardError):
        store.reader().read_values("Recursos")
    monkeypatch.setattr(repo, "read_values", actual_read)
    sync_sheets(repo, names=["Recursos"])
    assert ixs_rpc.execute_sheet("ixsRecursosLeer", (PROJECT,))["ok"]


def test_uncertain_append_is_not_retried_and_other_tabs_remain_readable(
    ixs_sources, monkeypatch
):
    repo = ixs_sources
    actual_read = repo.read_values
    before = len(repo.appended_rows)
    native_append = repo.append_row
    committed = False

    def append(*args):
        nonlocal committed
        native_append(*args)
        committed = True

    def read(name):
        if committed and name == ixs_planning.PLAN_SHEET:
            raise SheetsError("Read-back unavailable")
        return actual_read(name)

    monkeypatch.setattr(repo, "append_row", append)
    monkeypatch.setattr(repo, "read_values", read)
    response = ixs_rpc.execute_sheet(
        "ixsPlanGuardar",
        (
            "compromiso",
            {
                "idProyecto": PROJECT,
                "actividad": "Una sola vez",
                "fecha": "2026-11-30",
            },
        ),
    )
    assert not response["ok"]
    assert len(repo.appended_rows) == before + 1
    assert not ixs_rpc.execute_sheet("ixsPlanLeer", (PROJECT,))["ok"]
    assert ixs_rpc.execute_sheet("ixsClienteAccionesLeer", (PROJECT,))["ok"]


def test_changed_manual_source_rejects_preparation(ixs_sources, monkeypatch):
    calculate = results.calculate

    def change(*args):
        result = calculate(*args)
        mirror(ixs_client.SHEETS["info"], [list(ixs_client.HEADERS)])
        return result

    monkeypatch.setattr(results, "calculate", change)
    with pytest.raises(ValueError, match="manuales IXS cambiaron"):
        results.prepare(projects=[PROJECT])
    assert not OperationalPreparation.objects.exists()


def test_db_permissions_and_csrf_precede_source(ixs_sources, client, enforced):
    from apps.access.scope import AccessScope

    url = f"/api/v1/screens/proyectos/{PROJECT}/planeacion/compromiso/guardar/"
    with patch.object(writes, "execute", side_effect=AssertionError):
        enforced("Lectura", caps=frozenset({"view_operations"}))
        assert (
            client.post(url, {}, content_type="application/json").status_code
            == 403
        )
        enforced(
            "Limitado",
            caps=frozenset({"edit_operations"}),
            scope=AccessScope.limited(accounts=["ACME"]),
        )
        assert (
            client.post(url, {}, content_type="application/json").status_code
            == 403
        )
        enforced("Editor", caps=frozenset({"edit_operations"}))
        assert (
            Client(enforce_csrf_checks=True)
            .post(url, {}, content_type="application/json")
            .status_code
            == 403
        )


def test_prepare_command_defaults_to_readonly(ixs_sources):
    call_command("prepare_ixs_projects")
    assert not OperationalPreparation.objects.exists()


def test_known_unimported_sheet_is_not_an_empty_result(ixs_sources):
    name = ixs_client.SHEETS["parte"]
    SheetSnapshot.objects.filter(name=name).delete()
    mirror("__sheet_ids__", {name: 7})
    result = ixs_rpc.execute_sheet("ixsListarAccionesPartes", (PROJECT,))
    assert not result["ok"]
    assert name in result["error"]


def test_manual_tabs_are_independent_of_hour_cutoff(ixs_sources, settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-25T23:00:00-06:00"
    assert results.prepare(projects=[PROJECT])["ok"]
    before = store.identity("project_ixs")
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-27T23:00:00-06:00"
    assert store.identity("project_ixs") == before
    with patch.object(results, "calculate", side_effect=AssertionError):
        assert ixs_rpc.execute_sheet("ixsPlanLeer", (PROJECT,))["ok"]


def test_action_api_can_delete_only_the_project_record(ixs_sources, client):
    root = f"/api/v1/screens/proyectos/{PROJECT}/acciones/"
    saved = client.post(
        root + "guardar/",
        {
            "servicio": "ixs",
            "ID_Proyecto": "OTHER",
            "Accion": "Acción de prueba",
        },
        content_type="application/json",
    ).json()["data"]
    assert saved["ok"]
    uid = saved["uid"]
    foreign = client.post(
        "/api/v1/screens/proyectos/MCC.026/acciones/eliminar/",
        {
            "servicio": "ixs",
            "uid": uid,
        },
        content_type="application/json",
    ).json()["data"]
    assert not foreign["ok"]
    deleted = client.post(
        root + "eliminar/",
        {
            "servicio": "ixs",
            "uid": uid,
        },
        content_type="application/json",
    ).json()["data"]
    assert deleted["ok"]
    assert not any(row["uid"] == uid for row in deleted["acciones"]["filas"])

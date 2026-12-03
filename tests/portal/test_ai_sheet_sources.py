"""Local AI history and real writes retain native source effects."""

from copy import deepcopy
from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone

from apps.daily import ai_rpc
from apps.daily.services import ixs_ai, ixs_drive
from apps.datastore.models import SheetSnapshot
from apps.portal.services import ai_sheet_sources as source
from core.data_cache import read_revision
from core.exceptions import DashboardError
from tests.fakes import InMemorySheetRepository

pytestmark = pytest.mark.django_db


def snapshot(name, rows):
    SheetSnapshot.objects.update_or_create(
        name=name,
        defaults={"rows": rows, "synced_at": timezone.now()},
    )


@pytest.fixture
def local(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    for method in ("get", "set", "delete"):
        monkeypatch.setattr(
            cache, method, Mock(side_effect=AssertionError("File cache"))
        )
    rows = {
        ixs_ai.ANALYSIS_SHEET: [
            list(ixs_ai.ANALYSIS_HEADERS),
            ["P1", "2026-11-30", '{"resumen":["Guardado"]}', "[]"],
        ],
        ixs_ai.MEMORY_SHEET: [list(ixs_ai.MEMORY_HEADERS)],
        ixs_ai.MINUTES_SHEET: [list(ixs_ai.MINUTES_HEADERS)],
        ixs_drive.SHEET: [list(ixs_drive.HEADERS)],
    }
    for name, values in rows.items():
        snapshot(name, values)
    live = InMemorySheetRepository(deepcopy(rows))
    live.sheet_ids = lambda: {
        name: index for index, name in enumerate(live.sheets)
    }
    build = Mock(return_value=live)
    monkeypatch.setattr(source, "build_sheet_repository", build)
    return live, build


def test_histories_use_local_rows_and_preserve_ensure_without_http(local):
    _, build = local
    store = ai_rpc.build_ixs_store()
    assert ixs_ai.read_analysis(store, "P1")["analisis"] == {
        "resumen": ["Guardado"]
    }
    assert ixs_ai.read_memory(store, "P1")["actual"] is None
    assert ixs_ai.read_minutes(store, "P1")["filas"] == []
    assert ixs_drive.read_config(store, "P1")["ok"]
    build.assert_not_called()


def test_native_append_is_confirmed_once_and_does_not_invalidate_hours(local):
    live, build = local
    revision = read_revision()
    repository = source.AiSheets()
    values = ["uid", "P1", "2026-11-30", "Comité", "Contenido", "2026-11-30"]
    repository.append_row(ixs_ai.MINUTES_SHEET, values)
    assert live.appended_rows == [(ixs_ai.MINUTES_SHEET, values)]
    assert source.AiSheets().read_values(ixs_ai.MINUTES_SHEET)[-1] == values
    assert not source.AiSheets().rows[source.PENDING]
    assert read_revision() == revision
    build.assert_called_once_with(use_store=False)


def test_missing_native_sheet_is_really_created_and_confirmed(local):
    live, _ = local
    name = "AER_IA_Resumenes"
    repo = source.AiSheets()
    assert repo.ensure_sheet(name, ["UID", "Proyecto"])
    assert live.sheet_exists(name)
    assert source.AiSheets().read_values(name) == [["UID", "Proyecto"]]


def test_unconfirmed_write_blocks_old_copy_and_is_not_retried(
    local, monkeypatch
):
    live, _ = local
    monkeypatch.setattr(
        live, "read_values", Mock(side_effect=DashboardError("read-back"))
    )
    repository = source.AiSheets()
    with pytest.raises(DashboardError, match="No repitas el alta"):
        repository.append_row(ixs_ai.MINUTES_SHEET, ["uid"])
    assert len(live.appended_rows) == 1
    with pytest.raises(DashboardError, match="pendientes"):
        source.AiSheets().read_values(ixs_ai.MINUTES_SHEET)


def test_known_unimported_history_is_not_presented_as_empty(local):
    snapshot("__sheet_ids__", {"AER_IA_Minutas": 3})
    with pytest.raises(DashboardError, match="Falta sincronizar"):
        source.AiSheets().sheet_exists("AER_IA_Minutas")


def test_ai_linked_action_delete_reaches_source_and_updates_local_copy(local):
    live, _ = local
    name = "AER_Acciones_BeeckerCliente"
    values = [["UID", "ID_Proyecto"], ["a1", "P1"], ["a2", "P1"]]
    live.sheets[name] = deepcopy(values)
    snapshot(name, values)
    revision = read_revision()
    source.AiSheets().delete_row(name, 2)
    assert source.AiSheets().read_values(name) == [values[0], values[2]]
    assert live.sheets[name] == [values[0], values[2]]
    assert read_revision() == revision


def test_read_only_import_confirms_pending_without_remote_mutations(
    local, monkeypatch
):
    from apps.portal.management.commands import sync_ai_sources as command

    live, _ = local
    remote = Mock(wraps=live)
    remote.sheet_ids.return_value = live.sheet_ids()
    monkeypatch.setattr(command, "build_sheet_repository", lambda **kw: remote)
    source.pending(ixs_ai.MINUTES_SHEET)
    revision = read_revision()
    out = StringIO()
    call_command("sync_ai_sources", apply=True, stdout=out)
    assert not source.AiSheets().rows[source.PENDING]
    assert read_revision() == revision
    for name in (
        "append_row",
        "write_row",
        "write_cell",
        "delete_row",
        "ensure_sheet",
    ):
        getattr(remote, name).assert_not_called()

"""Prepared batches keep native amounts, selection and source-write effects."""

from copy import deepcopy
from datetime import datetime
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.management import call_command
from django.db import DatabaseError
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.datastore.services.locks import sync_lock
from apps.ejecutivo import account_rpc
from apps.ejecutivo.services import account_actions
from apps.portal.models import OperationalPreparation
from apps.portal.services import account_batch_results as batches
from apps.portal.services import account_source_actions as writes
from apps.portal.services import operational_results as store
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.operational_pages import Memory
from core.data_cache import bump_revision, read_revision
from core.exceptions import SheetsError
from core.time_entries.models import TimeEntry
from core.utils.locks import LockTimeoutError
from tests.ejecutivo.test_account_parity import RecordingRepository
from tests.portal.test_entity_prepared import local_sources  # noqa: F401

pytestmark = pytest.mark.django_db
CLIENT = "BatchAccount"


def mpb_row(pid, state, saved=None):
    row = [""] * 64
    for index, value in {
        1: CLIENT,
        2: pid,
        4: pid,
        5: "AER",
        6: "2026-01-01",
        8: timezone.localdate().isoformat(),
        19: state,
        20: "DM",
        32: 10,
        63: saved,
    }.items():
        row[index] = value
    return row


@pytest.fixture
def batch_source(local_sources, monkeypatch):  # noqa: F811
    header = [""] * 64
    for index, value in {
        1: "CLIENTE",
        2: "ID",
        4: "NOMBRE",
        5: "SERVICE",
        6: "INICIO",
        8: "FIN",
        19: "ESTATUS",
        20: "Delivery Manager",
        32: "HORAS",
    }.items():
        header[index] = value
    rows = [
        header,
        mpb_row("AER.BAT.001", "Completed"),
        mpb_row("TYM.BAT.002", "Development"),
        mpb_row("TYM.BAT.003", "Completed", 7),
    ]
    SheetSnapshot.objects.update_or_create(
        name="MPB", defaults={"rows": rows, "synced_at": timezone.now()}
    )
    loader = Mock(
        side_effect=lambda pid, dates: [
            TimeEntry(
                "one",
                pid,
                "Ana",
                datetime.combine(timezone.localdate(), datetime.min.time()),
                3.25,
                True,
                0,
            ),
            TimeEntry(
                "two",
                pid,
                "Ana",
                datetime.combine(timezone.localdate(), datetime.min.time()),
                1.75,
                False,
                0,
            ),
        ]
    )
    monkeypatch.setattr(
        store, "loader", lambda **kwargs: SimpleNamespace(load_project=loader)
    )
    return rows, loader


@pytest.mark.parametrize(
    "offset,limit,ids",
    [
        (0, 3, None),
        (0, 1, None),
        (1, 1, None),
        (-5, 99, None),
        ("bad", 2, None),
        (0, 4, ["AER.BAT.001", "unknown", "TYM.BAT.003"]),
        (0.5, 1.5, ["TYM.BAT.002"]),
        (99, 3, None),
    ],
)
def test_prepared_batches_match_native_selection_and_planned_writes(
    batch_source, monkeypatch, offset, limit, ids
):
    _, loader = batch_source
    reader = LocalSheets()
    expected_writes = []
    expected = account_actions.load_account_consumption(
        (reader, reader),
        (CLIENT, offset, limit, ids),
        loader,
        timezone.localdate(),
        Memory(),
        persist=lambda rows: expected_writes.extend(rows),
    )
    assert batches.prepare(clients=[CLIENT])["ok"]
    actual_writes = []
    monkeypatch.setattr(
        batches,
        "persist_burns",
        lambda reader, client, rows, revision: actual_writes.extend(rows),
    )
    monkeypatch.setattr(
        store, "loader", Mock(side_effect=AssertionError("Prepared read"))
    )
    actual = batches.load(CLIENT, offset, limit, ids)
    assert actual == expected
    assert actual_writes == expected_writes


def test_preparation_does_not_open_a_writer_and_saved_burn_does_not_rewrite(
    batch_source, monkeypatch
):
    factory = Mock(side_effect=AssertionError("Source writer"))
    monkeypatch.setattr(writes, "build_sheet_repository", factory)
    assert batches.prepare(clients=[CLIENT])["ok"]
    value = account_rpc.get_account_consumption(CLIENT, 0, 3, ["TYM.BAT.003"])
    assert value["items"] == [
        {"id": "TYM.BAT.003", "burn": 7, "guardado": True}
    ]
    factory.assert_not_called()


def live_repository(rows):
    sheets = deepcopy(LocalSheets().rows)
    sheets.pop("__sheet_ids__", None)
    sheets["MPB"] = deepcopy(rows)
    return RecordingRepository(sheets)


def test_closed_burn_keeps_native_cell_writes_and_refreshes_snapshot(
    batch_source, monkeypatch
):
    rows, _ = batch_source
    native = live_repository(rows)
    account_actions.save_burns(native, native, [(2, 5)])
    live = live_repository(rows)
    factory = Mock(return_value=live)
    monkeypatch.setattr(writes, "build_sheet_repository", factory)
    old_revision = read_revision()
    result = account_rpc.get_account_consumption(CLIENT, 0, 3, ["AER.BAT.001"])
    assert result["items"][0]["burn"] == 5
    assert live.writes == native.writes
    factory.assert_called_once_with(use_store=False)
    assert SheetSnapshot.objects.get(name="MPB").rows == live.sheets["MPB"]
    assert read_revision() != old_revision
    monkeypatch.setattr(
        store, "loader", Mock(side_effect=AssertionError("Saved in MPB"))
    )
    assert (
        account_rpc.get_account_consumption(CLIENT, 0, 3, ["AER.BAT.001"])[
            "items"
        ][0]["guardado"]
        is True
    )


@pytest.mark.parametrize(
    "column,value",
    [(2, "Other.Project"), (6, "2025-01-01"), (19, "Development")],
)
def test_changed_row_is_not_overwritten(
    batch_source, monkeypatch, column, value
):
    rows, _ = batch_source
    live = live_repository(rows)
    live.sheets["MPB"][1][column] = value
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    result = account_rpc.get_account_consumption(CLIENT, 0, 3, ["AER.BAT.001"])
    assert result["items"][0]["burn"] == 5
    assert live.writes == []
    assert live.sheets["MPB"][1][63] is None


def test_live_positive_burn_is_preserved_and_becomes_visible(
    batch_source, monkeypatch
):
    rows, _ = batch_source
    live = live_repository(rows)
    live.sheets["MPB"][1][63] = 12
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    account_rpc.get_account_consumption(CLIENT, 0, 3, ["AER.BAT.001"])
    assert not any(write[1] == 2 for write in live.writes)
    assert SheetSnapshot.objects.get(name="MPB").rows[1][63] == 12


def test_source_revision_change_prevents_persistence(batch_source, monkeypatch):
    rows, _ = batch_source
    reader = LocalSheets()
    live = live_repository(rows)
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    revision = read_revision()
    bump_revision()
    writes.persist_burns(reader, CLIENT, [(2, 5)], revision)
    assert live.writes == []


def test_source_write_failure_keeps_calculated_values(
    batch_source, monkeypatch
):
    rows, _ = batch_source
    live = live_repository(rows)
    original = live.write_cell

    def broken(sheet, row, column, value):
        if row == 2:
            raise SheetsError("offline")
        original(sheet, row, column, value)

    monkeypatch.setattr(live, "write_cell", broken)
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    result = account_rpc.get_account_consumption(CLIENT, 0, 3, ["AER.BAT.001"])
    assert result["items"][0]["burn"] == 5
    assert SheetSnapshot.objects.get(name="MPB").rows[1][63] is None


def test_mirror_failure_keeps_previous_valid_copy(batch_source, monkeypatch):
    rows, _ = batch_source
    live = live_repository(rows)
    live.sheets["MPB"][1][63] = 5
    previous = deepcopy(SheetSnapshot.objects.get(name="MPB").rows)
    monkeypatch.setattr(
        writes, "save_snapshot", Mock(side_effect=DatabaseError("db"))
    )
    assert writes.refresh_snapshot(live, "MPB") is False
    assert SheetSnapshot.objects.get(name="MPB").rows == previous


def test_shared_write_lock_obeys_existing_sync_lock(local_sources):  # noqa: F811
    with sync_lock("hojas", 900) as acquired:
        assert acquired
        with pytest.raises(LockTimeoutError), writes.write_lock(0):
            pytest.fail("Must not enter")


def test_opportunity_keeps_native_append_and_updates_local_copy(
    local_sources,  # noqa: F811
    monkeypatch,
):
    reader = LocalSheets()
    sheets = {
        key: deepcopy(value)
        for key, value in reader.rows.items()
        if isinstance(value, list)
    }
    payload = {
        "name": "New opportunity",
        "manager": "DM",
        "stage": "Proposal",
        "hours": 12,
        "close": "2026-12-01",
    }
    native = RecordingRepository(deepcopy(sheets))
    expected = account_actions.save_opportunity(
        (native, native), CLIENT, payload, Memory()
    )
    live = RecordingRepository(deepcopy(sheets))
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    result = account_rpc.save_account_opportunity(CLIENT, payload)
    assert result == expected
    assert live.writes == native.writes
    sheet = live.writes[0][0]
    assert SheetSnapshot.objects.get(name=sheet).rows == live.sheets[sheet]
    assert any(
        item["name"] == "New opportunity"
        for item in account_rpc.get_account_opportunities(CLIENT)["items"]
    )


@pytest.mark.parametrize("bad_name", ["", "=BAD()"])
def test_opportunity_validation_is_preserved(
    local_sources,  # noqa: F811
    monkeypatch,
    bad_name,
):
    live = live_repository([])
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    result = account_rpc.save_account_opportunity(
        CLIENT, {"name": bad_name, "manager": "DM", "stage": "Proposal"}
    )
    assert not result["ok"]
    assert not live.writes


def test_source_change_invalidates_prepared_burns(batch_source, monkeypatch):
    _, loader = batch_source
    batches.prepare(clients=[CLIENT])
    before = loader.call_count
    bump_revision()
    batches.load(CLIENT, 0, 1, ["TYM.BAT.002"], write_sources=False)
    assert loader.call_count > before


def test_command_requires_apply(batch_source):
    call_command("prepare_account_consumption", stdout=StringIO())
    assert not OperationalPreparation.objects.filter(
        kind="account_burns"
    ).exists()


def test_default_preparation_includes_known_account_names(batch_source):
    with store.preparation_scope() as state:
        store.stage("account", {"client": CLIENT}, {"ok": True})
        store.publish(state, read_revision())
    batches.prepare()
    assert (
        store.read("account_burns", {"client": CLIENT})["aer.bat.001"]["burn"]
        == 5
    )


def test_generation_change_during_preparation_does_not_publish(
    batch_source, monkeypatch
):
    original = batches.calculate

    def changed(client):
        value = original(client)
        bump_revision()
        return value

    monkeypatch.setattr(batches, "calculate", changed)
    with pytest.raises(ValueError, match="fuentes"):
        batches.prepare(clients=[CLIENT])
    assert not OperationalPreparation.objects.filter(
        kind="account_burns"
    ).exists()


def test_opportunity_mirror_warning_does_not_repeat_append(
    local_sources,  # noqa: F811
    monkeypatch,
):
    live = live_repository([])
    monkeypatch.setattr(writes, "build_sheet_repository", lambda **kwargs: live)
    monkeypatch.setattr(writes, "refresh_snapshot", lambda *args: False)
    result = account_rpc.save_account_opportunity(
        CLIENT, {"name": "New sale", "manager": "DM", "stage": "Proposal"}
    )
    assert result["ok"]
    assert result["warning"]
    assert len(live.writes) == 1

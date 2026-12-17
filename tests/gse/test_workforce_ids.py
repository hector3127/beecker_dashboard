"""Clockify IDs are local HR evidence; no worksheet is ever written."""

from copy import deepcopy
from unittest.mock import Mock

import pytest

from apps.datastore.models import Person, PersonAlias
from apps.gse.rpc import get_gse_clockify_ids
from apps.gse.services.clockify_ids import (
    IdsContext,
    get_clockify_ids,
    local_month_identities,
    write_ids,
)
from apps.profitability.models import SourceSnapshot, WorkforcePerson
from apps.profitability.workforce import save_workforce
from apps.profitability.workforce_identities import evidence_name
from tests.gse.test_writes import FakeClient
from tests.portal.test_workforce_capacity import employee, entry
from tests.portal.test_workforce_capacity import source as source
from tests.profitability.test_workforce import sheets as sheets

pytestmark = pytest.mark.django_db


def context(client=None):
    return IdsContext(Mock(), client, "workspace", local_month_identities)


def test_local_report_links_hr_without_touching_sheets_or_hr_fields(source):
    p = employee(source, uid="")
    entry(3)
    before = deepcopy(source.rows)
    observed = source.synced_at
    ctx = context()
    result = get_clockify_ids(ctx, "2026-12", True)
    p.refresh_from_db()
    source.refresh_from_db()
    assert result["guardados"] == 1
    assert p.link_status == "matched" and p.clockify_user_id == "u1"
    assert source.rows == before and source.synced_at == observed
    assert source.revision == 2
    ctx.sheets.assert_not_called()
    assert not ctx.sheets.mock_calls
    first_fingerprint = source.fingerprint
    assert get_clockify_ids(ctx, "2026-12", True)["guardados"] == 0
    source.refresh_from_db()
    assert source.revision == 2 and source.fingerprint == first_fingerprint


def test_conflicting_id_is_pending_and_never_replaces_confirmed_id(source):
    p = employee(source)
    result = write_ids(Mock(), [("Ana", "different")])
    p.refresh_from_db()
    assert result["guardados"] == 0 and result["pendientes"] == ["Ana"]
    assert p.clockify_user_id == "u1"
    assert p.link_status == "ambiguous"
    assert p.candidates == ["different", "u1"]


def test_id_shared_by_two_people_never_selects_one_arbitrarily(source):
    employee(source, uid="")
    employee(source, name="Luis", uid="")
    result = write_ids(Mock(), [("Ana", "same"), ("Luis", "same")])
    assert result["guardados"] == 0
    assert WorkforcePerson.objects.filter(link_status="ambiguous").count() == 2
    assert not WorkforcePerson.objects.exclude(clockify_user_id="").exists()


def test_complete_users_list_can_link_a_person_without_local_hours(source):
    p = employee(source, uid="")
    client = FakeClient(
        [
            {
                "status": 200,
                "body": [{"name": "Ana", "id": "from-users"}],
            }
        ]
    )
    ctx = context(client)
    result = get_clockify_ids(ctx, "2026-12", False)
    p.refresh_from_db()
    assert result["ok"] and result["guardados"] == 1
    assert p.clockify_user_id == "from-users"
    assert not ctx.sheets.mock_calls


def test_known_alias_cannot_hide_an_id_conflict(source):
    p = employee(source)
    catalog = Person.objects.create(
        key="ana", name="Ana", clockify_user_id="u1"
    )
    PersonAlias.objects.create(key="ana alias", person=catalog)
    result = write_ids(Mock(), [("Ana Alias", "other")])
    p.refresh_from_db()
    assert result["pendientes"] == ["Ana"]
    assert p.link_status == "ambiguous"


def test_evidence_survives_hr_reimport(sheets, settings):
    settings.PLANILLA_MASTER_SPREADSHEET_ID = "hr"
    save_workforce("hr", sheets)
    result = write_ids(Mock(), [("Ana Perez", "confirmed")])
    revision = result["revision"]
    assert result["guardados"] == 1
    saved = save_workforce("hr", sheets)
    assert saved["revision"] == revision
    assert (
        WorkforcePerson.objects.get(key="ana perez").clockify_user_id
        == "confirmed"
    )


def test_reimport_cannot_forget_conflicting_evidence(sheets, settings):
    settings.PLANILLA_MASTER_SPREADSHEET_ID = "hr"
    save_workforce("hr", sheets)
    write_ids(None, [("Ana Perez", "first")])
    write_ids(None, [("Ana Perez", "second")])
    save_workforce("hr", sheets)
    person = WorkforcePerson.objects.get(key="ana perez")
    assert person.link_status == "ambiguous"
    assert person.candidates == ["first", "second"]


def test_users_403_uses_local_hours_without_building_sheet_context(
    source, monkeypatch
):
    employee(source, uid="")
    entry(3)
    client = FakeClient([{"status": 403, "body": {}}])
    monkeypatch.setattr("apps.gse.rpc.ClockifyClient", lambda *a: client)
    monkeypatch.setattr(
        "apps.gse.rpc.build_context",
        lambda *a: pytest.fail("No legacy context"),
    )
    monkeypatch.setattr(
        "apps.gse.rpc.build_sheet_repository",
        lambda: pytest.fail("No Sheets repository"),
    )
    from django.conf import settings

    monkeypatch.setattr(settings, "CLOCKIFY_API_KEY", "test-only")
    result = get_gse_clockify_ids("2026-12")
    assert result["ok"] and result["guardados"] == 1
    assert "Clockify local" in result["fuente"]


def test_incomplete_users_list_does_not_write_partial_evidence(source):
    employee(source, uid="")
    full = [{"name": "Ana", "id": str(i)} for i in range(200)]
    client = FakeClient([{"status": 200, "body": full}])
    ticks = iter([0, 41])
    ctx = IdsContext(
        Mock(), client, "workspace", local_month_identities, lambda: next(ticks)
    )
    result = get_clockify_ids(ctx, "2026-12", False)
    assert not result["ok"] and "demasiado largo" in result["error"]
    assert not SourceSnapshot.objects.filter(pk=evidence_name()).exists()
    assert WorkforcePerson.objects.get().link_status == "unmatched"


def test_missing_hr_never_falls_back_to_old_sheet(settings):
    settings.PLANILLA_MASTER_SPREADSHEET_ID = "missing"
    ctx = context()
    result = get_clockify_ids(ctx, "2026-12", True)
    assert not result["ok"] and "Planilla Máster" in result["error"]
    assert not ctx.sheets.mock_calls


def test_concurrent_hr_revision_rejects_stale_search(source):
    employee(source, uid="")
    client = FakeClient(
        [{"status": 200, "body": [{"name": "Ana", "id": "u1"}]}]
    )
    original = client.get_users_page

    def changed(*args):
        response = original(*args)
        source.revision += 1
        source.save(update_fields=["revision"])
        return response

    client.get_users_page = changed
    result = get_clockify_ids(context(client), "2026-12", False)
    assert not result["ok"] and "cambió" in result["error"]
    assert not SourceSnapshot.objects.filter(pk=evidence_name()).exists()
    assert WorkforcePerson.objects.get().clockify_user_id == ""

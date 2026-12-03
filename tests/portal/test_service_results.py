"""Persistent service state preserves TTL, types and legacy prompt edits."""

from datetime import timedelta
from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.db import DatabaseError
from django.utils import timezone

from apps.daily import ai_rpc, rpc
from apps.daily.services.claude_assist import RISK_PROMPT_KEY
from apps.daily.services.work_items import cached_items
from apps.portal.models import ServiceResult
from apps.portal.services import service_results as storage
from core.data_cache import bump_revision
from core.sheets.read_cache import SheetReadCache

pytestmark = pytest.mark.django_db


def test_db_values_preserve_types_zero_permanent_and_expired(monkeypatch):
    store = storage.DatabaseResults("test")
    now = timezone.now()
    monkeypatch.setattr(storage.timezone, "now", lambda: now)
    value = ({"date": now, "tuple": (1, "x"), "set": {4}}, [])
    store.set("answer", value, 60)
    store.set("prompt", "personalizado", None)
    store.set("zero", 0, 0)
    assert storage.DatabaseResults("test").get("answer") == value
    assert store.get("zero") is None
    monkeypatch.setattr(
        storage.timezone, "now", lambda: now + timedelta(seconds=61)
    )
    assert store.get("answer", "expired") == "expired"
    assert store.get("prompt") == "personalizado"
    assert store.delete("prompt")
    assert store.get("prompt") is None


def test_namespaces_and_installations_do_not_share_values(settings):
    store = storage.DatabaseResults("ai")
    store.set("same", "first")
    assert storage.DatabaseResults("daily").get("same") is None
    settings.GOOGLE_SPREADSHEET_ID = "another-sheet"
    assert store.get("same") is None
    assert ServiceResult.objects.count() == 1


def test_source_generation_invalidates_legacy_results_but_keeps_prompts(
    settings,
):
    settings.AZURE_STORE_ENABLED = True
    store = storage.DatabaseResults("azure_gateway")
    store.set("azure:v1:projects", ["P1"], 60)
    prompts = storage.DatabaseResults("project_ai")
    prompts.set(RISK_PROMPT_KEY, "custom", None)
    bump_revision()
    assert store.get("azure:v1:projects") is None
    assert prompts.get(RISK_PROMPT_KEY) == "custom"


def test_factories_and_sheet_fallback_never_use_file_cache(
    settings, monkeypatch
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    for method in ("get", "set", "delete"):
        monkeypatch.setattr(
            cache, method, Mock(side_effect=AssertionError("File cache"))
        )
    prompt = ai_rpc.build_claude()
    prompt.store.set(RISK_PROMPT_KEY, "Prompt", None)
    assert ai_rpc.build_claude().store.get(RISK_PROMPT_KEY) == "Prompt"
    assert isinstance(rpc.build_daily_azure().cache, storage.DatabaseResults)
    sheets = SheetReadCache("sheet", 300)
    sheets.set_values("Unknown", [["col"], ["value"]])
    assert SheetReadCache("sheet", 300).get_values("Unknown") == [
        ["col"],
        ["value"],
    ]
    sheets.invalidate_values("Unknown")
    assert sheets.get_values("Unknown") is None


def test_db_failure_never_uses_disk_fallback(monkeypatch):
    monkeypatch.setattr(
        ServiceResult.objects,
        "filter",
        Mock(side_effect=DatabaseError("offline")),
    )
    with pytest.raises(DatabaseError):
        storage.DatabaseResults("ai").get("key")


def test_prompt_import_does_not_overwrite_db_and_is_not_replayed(monkeypatch):
    prompts = {
        RISK_PROMPT_KEY: "old prompt",
        "daily:claude:prompt_issue": "issue",
    }
    old = Mock(side_effect=lambda key: prompts.get(key))
    monkeypatch.setattr(cache, "get", old)
    store = storage.DatabaseResults("project_ai")
    store.set(RISK_PROMPT_KEY, "new DB prompt", None)
    out = StringIO()
    call_command("import_ai_prompts", stdout=out)
    old.assert_not_called()
    call_command("import_ai_prompts", apply=True, stdout=out)
    assert store.get(RISK_PROMPT_KEY) == "new DB prompt"
    assert store.get("daily:claude:prompt_issue") == "issue"
    store.delete("daily:claude:prompt_issue")
    old.reset_mock()
    call_command("import_ai_prompts", apply=True, stdout=out)
    old.assert_not_called()
    assert store.get("daily:claude:prompt_issue") is None
    assert "old prompt" not in out.getvalue()


def test_legacy_daily_answers_keep_same_reuse_and_force_refresh(
    settings, monkeypatch
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.AZURE_DEVOPS_ORGANIZATION = "org"
    settings.AZURE_DEVOPS_PAT = "test-pat"
    settings.AZURE_DEVOPS_PROJECT = "P1"
    for method in ("get", "set", "delete"):
        monkeypatch.setattr(
            cache, method, Mock(side_effect=AssertionError("File cache"))
        )
    load = Mock(return_value=[{"id": 1}])
    first = cached_items(rpc.build_daily_azure(), "pending", False, load)
    second = cached_items(rpc.build_daily_azure(), "pending", False, load)
    assert first == ([{"id": 1}], False)
    assert second == ([{"id": 1}], True)
    assert load.call_count == 1
    cached_items(rpc.build_daily_azure(), "pending", True, load)
    assert load.call_count == 2


def test_legacy_gateway_uses_database_and_preserves_actual_client_calls(
    settings, monkeypatch
):
    from apps.azure_devops import gateway

    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.AZURE_DEVOPS_ORGANIZATION = "org"
    settings.AZURE_DEVOPS_PAT = "test-pat"
    monkeypatch.setattr(gateway, "stored_project_names", lambda: None)
    monkeypatch.setattr(gateway, "stored_work_items", lambda project: None)
    monkeypatch.setattr(gateway, "stored_iterations", lambda project: None)
    client = Mock()
    client.list_project_names.return_value = ["P1"]
    client.list_work_items.return_value = [{"id": 1}]
    client.list_iterations.return_value = [{"id": "iteration"}]
    monkeypatch.setattr(
        gateway.AzureDevOpsGateway, "_build_client", lambda self: client
    )
    for method in ("get", "set", "delete"):
        monkeypatch.setattr(
            cache, method, Mock(side_effect=AssertionError("File cache"))
        )
    for _ in range(2):
        reader = gateway.AzureDevOpsGateway()
        assert reader.list_project_names() == ["P1"]
        assert reader.list_work_items("P1") == [{"id": 1}]
        assert reader.list_iterations("P1") == [{"id": "iteration"}]
    assert client.list_project_names.call_count == 1
    assert client.list_work_items.call_count == 1
    assert client.list_iterations.call_count == 1

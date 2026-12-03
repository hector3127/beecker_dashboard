"""Known project task metadata is refreshed outside requests, without hours."""

from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.management import CommandError, call_command

from apps.datastore.services import clockify_catalog
from apps.datastore.services import project_tasks_sync as tasks
from tests.clockify.test_project_views_parity import FakeClient
from tests.portal.test_project_clockify_prepared import (
    project_sources,  # noqa: F401
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def catalog(project_sources):  # noqa: F811
    clockify_catalog.sync_catalog(FakeClient(), "ws")


def test_known_projects_resolve_native_links_once(catalog):
    ids, errors = tasks.resolve_projects(
        ["RAS.001", "RAS.001_CR1", "AER.AWN.001", "UNKNOWN"]
    )
    assert ids == ["p1", "p2"]
    assert len(errors) == 1 and "UNKNOWN" in errors[0]


def test_sync_publishes_complete_tasks_including_empty_catalog(
    catalog, monkeypatch
):
    fetch = Mock(
        side_effect=lambda pid: (
            ([{"id": "t", "name": "S1", "status": "ACTIVE"}], "")
            if pid == "p1"
            else ([], "")
        )
    )
    monkeypatch.setattr(tasks, "download", fetch)
    result = tasks.sync_tasks(["RAS.001", "RAS.001_CR1", "AER.AWN.001"])
    assert result == {"projects": 2, "saved": 2, "tasks": 1, "errors": []}
    assert fetch.call_count == 2
    assert clockify_catalog.read_tasks("ws", "p1")[0]["name"] == "S1"
    assert clockify_catalog.read_tasks("ws", "p2") == []


def test_catalog_refresh_and_failed_download_keep_previous_valid_tasks(
    catalog, monkeypatch
):
    previous = [{"id": "old", "name": "Previous", "status": "ACTIVE"}]
    clockify_catalog.save_tasks("ws", "p1", previous)
    clockify_catalog.sync_catalog(FakeClient(), "ws", invalidate_tasks=False)
    monkeypatch.setattr(tasks, "download", lambda pid: (None, "offline"))
    result = tasks.sync_tasks(["RAS.001"])
    assert result["saved"] == 0 and result["errors"] == ["offline"]
    assert clockify_catalog.read_tasks("ws", "p1") == previous


def test_invalid_task_response_does_not_replace_valid_data(
    catalog, monkeypatch
):
    clockify_catalog.save_tasks("ws", "p1", [])
    monkeypatch.setattr(
        tasks,
        "download",
        lambda pid: ([{"id": "duplicate"}, {"id": "duplicate"}], ""),
    )
    assert tasks.sync_tasks(["RAS.001"])["errors"]
    assert clockify_catalog.read_tasks("ws", "p1") == []


def test_read_only_command_does_not_download_or_write(catalog, monkeypatch):
    fetch = Mock(side_effect=AssertionError("Download"))
    monkeypatch.setattr(tasks, "download", fetch)
    call_command("sync_project_tasks", projects=["RAS.001"], stdout=StringIO())
    fetch.assert_not_called()
    assert clockify_catalog.read_tasks("ws", "p1") is None


def test_main_sync_enables_known_tasks_in_database_mode(catalog, monkeypatch):
    from apps.datastore.management.commands import sync_datastore

    call = Mock()
    monkeypatch.setattr(sync_datastore, "call_command", call)
    assert sync_datastore.Command().sync_read_sources({"sin_azure": True}) == []
    assert call.call_args.kwargs["known_tasks"] is True
    assert call.call_args.kwargs["fuente"] == "clockify"


def test_read_source_job_downloads_only_known_tasks(
    catalog, monkeypatch, settings
):
    from apps.datastore.management.commands import sync_read_sources

    settings.CLOCKIFY_API_KEY = "test"
    monkeypatch.setattr(
        sync_read_sources, "ClockifyClient", lambda key: FakeClient()
    )
    sync = Mock(return_value={"saved": 1, "tasks": 3, "errors": []})
    monkeypatch.setattr(tasks, "sync_tasks", sync)
    call_command(
        "sync_read_sources",
        fuente="clockify",
        known_tasks=True,
        stdout=StringIO(),
    )
    sync.assert_called_once_with()


def test_read_source_job_reports_task_failures(catalog, monkeypatch, settings):
    from apps.datastore.management.commands import sync_read_sources

    settings.CLOCKIFY_API_KEY = "test"
    monkeypatch.setattr(
        sync_read_sources, "ClockifyClient", lambda key: FakeClient()
    )
    monkeypatch.setattr(
        tasks,
        "sync_tasks",
        lambda: {"saved": 0, "tasks": 0, "errors": ["Task failure"]},
    )
    with pytest.raises(CommandError, match="Task failure"):
        call_command(
            "sync_read_sources",
            fuente="clockify",
            known_tasks=True,
            stdout=StringIO(),
        )

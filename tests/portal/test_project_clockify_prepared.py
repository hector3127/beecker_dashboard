"""Clockify sections retain native ranges, records, tasks and error bodies."""

from io import StringIO
from unittest.mock import Mock

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone

from apps.clockify import project_rpc
from apps.clockify.exceptions import ClockifyProjectError
from apps.datastore.models import SheetSnapshot
from apps.datastore.services.locks import sync_lock
from apps.portal.api import project_detail as api
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_results as store
from apps.portal.services import project_clockify_results as sections
from core.data_cache import bump_revision, read_revision
from core.rpc.registry import get_rpc_function
from tests.clockify.test_project_views_parity import DATA, TODAY, build, cell

pytestmark = pytest.mark.django_db
ROUTES = {
    "range": ("clockify-rango/", "clockify_range", "project_range"),
    "stages": ("etapas/", "stages_dashboard", "project_stages"),
    "entries": ("registros/", "records_dashboard", "project_entries"),
    "tasks": ("tasks/", "tasks_dashboard", "tasks_summary"),
}
OPERATION_SECTIONS = project_rpc.PREPARED_READS


@pytest.fixture
def project_sources(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.CLOCKIFY_WORKSPACE_ID = "ws"
    monkeypatch.setattr(timezone, "localdate", lambda *a, **k: TODAY)
    for name, rows in DATA["SHEETS"].items():
        SheetSnapshot.objects.create(
            name=name,
            rows=[[cell(v) for v in row] for row in rows],
            synced_at=timezone.now(),
        )
    _, loader, _ = build()
    monkeypatch.setattr(store, "loader", lambda **k: loader)
    for method in (
        "get",
        "set",
        "get_many",
        "set_many",
        "delete",
        "delete_many",
    ):
        monkeypatch.setattr(
            cache, method, Mock(side_effect=AssertionError("File cache"))
        )
    monkeypatch.setattr(
        "requests.sessions.Session.request",
        Mock(side_effect=AssertionError("Network")),
    )
    monkeypatch.setattr(
        api,
        "build_sheet_repository",
        Mock(side_effect=AssertionError("Sheet factory")),
    )
    monkeypatch.setattr(
        project_rpc,
        "build_sheet_repository",
        Mock(side_effect=AssertionError("Sheet factory")),
    )
    monkeypatch.setattr(
        project_rpc,
        "build_clockify_loader",
        Mock(side_effect=AssertionError("Clockify factory")),
    )
    return loader


def original(section, pid, loader):
    repo = store.reader()
    source = getattr(project_rpc, ROUTES[section][2])
    return source(
        repo,
        pid,
        **({"loader": loader} if section in {"entries", "tasks"} else {}),
    )


@pytest.mark.parametrize("operation", DATA["OPERATIONS"])
def test_native_operations_match_prepared_public_api_and_registry(
    project_sources, monkeypatch, client, operation
):
    name, args = operation
    pid = args[0].strip()
    section = OPERATION_SECTIONS[name]
    expected = original(section, pid, project_sources)
    sections.prepare(projects=[pid])
    monkeypatch.setattr(
        sections, "calculate", Mock(side_effect=AssertionError("Rebuild"))
    )
    assert sections.read(section, pid) == expected
    assert getattr(api, ROUTES[section][1])(pid) == expected
    assert get_rpc_function(name)(pid) == expected
    response = client.get(
        "/api/v1/screens/proyectos/" + pid + "/" + ROUTES[section][0]
    )
    assert response.status_code == 200
    assert response.json()["data"] == expected


def test_new_selection_does_not_publish(project_sources):
    for section in ROUTES:
        value = sections.read(section, "RAS.001")
        assert value == original(section, "RAS.001", project_sources)
    assert not OperationalPreparation.objects.exists()


def test_source_change_reads_current_facts_without_publishing(
    project_sources, monkeypatch
):
    sections.prepare(projects=["RAS.001"])
    count = OperationalPreparation.objects.count()
    bump_revision()
    calculate = Mock(return_value=({"ok": False, "error": "Current"}, False))
    monkeypatch.setattr(sections, "calculate", calculate)
    assert sections.read("entries", "RAS.001")["error"] == "Current"
    assert OperationalPreparation.objects.count() == count


def test_missing_tasks_keep_native_response_but_preparation_is_partial(
    project_sources, monkeypatch
):
    monkeypatch.setattr(
        project_sources,
        "load_project_tasks",
        Mock(side_effect=ClockifyProjectError("Missing tasks")),
    )
    expected = original("tasks", "RAS.001", project_sources)
    assert expected["ok"]
    result = sections.prepare(projects=["RAS.001"])
    assert "tasks: RAS.001" in result["error"]
    assert sections.read("tasks", "RAS.001") == expected
    assert (
        store._complete(sections.KINDS["tasks"], {"project_id": "RAS.001"})
        is False
    )


def test_missing_range_stays_null_and_partial(project_sources):
    sections.prepare(projects=["UNKNOWN"])
    assert sections.read("range", "UNKNOWN") == {
        "ok": True,
        "fechaInicio": None,
        "fechaFin": None,
    }
    assert (
        store._complete(sections.KINDS["range"], {"project_id": "UNKNOWN"})
        is False
    )
    assert sections.read("entries", "UNKNOWN")["ok"] is False


def test_generation_change_aborts_entire_publication(
    project_sources, monkeypatch
):
    original_calculate = sections.calculate

    def changed(*args):
        value = original_calculate(*args)
        bump_revision()
        return value

    monkeypatch.setattr(sections, "calculate", changed)
    with pytest.raises(ValueError, match="fuentes"):
        sections.prepare(projects=["RAS.001"])
    assert not OperationalPreparation.objects.exists()


def test_existing_partials_are_not_hidden_on_stale_only_preparation(
    project_sources, monkeypatch
):
    sections.prepare(projects=["UNKNOWN"])
    monkeypatch.setattr(
        sections, "calculate", Mock(side_effect=AssertionError("Rebuild"))
    )
    assert not sections.prepare(projects=["UNKNOWN"], only_stale=True)["ok"]


def test_shared_job_lock_prevents_duplicate_preparation(
    project_sources, monkeypatch
):
    monkeypatch.setattr(
        sections, "calculate", Mock(side_effect=AssertionError("Rebuild"))
    )
    with sync_lock("operational:project-clockify", 7200):
        assert not sections.prepare(projects=["RAS.001"])["ok"]


def test_preparation_discovers_known_project_bases(
    project_sources, monkeypatch
):
    with store.preparation_scope() as state:
        store.stage("project_base", {"project_id": "RAS.001"}, {})
        store.publish(state, read_revision())
    monkeypatch.setattr(store, "population", lambda: [])
    sections.prepare()
    assert sections.read("entries", "RAS.001")["ok"]


def test_command_without_apply_does_not_publish(project_sources):
    call_command("prepare_project_clockify", stdout=StringIO())
    assert not OperationalPreparation.objects.exists()


def test_forced_refresh_still_uses_local_reports_and_restores_context(
    project_sources, monkeypatch
):
    from core.utils.source_refresh import force_sources

    seen = []

    def entries(*args, **kwargs):
        seen.append(force_sources.get())
        return {"ok": True, "registros": []}

    monkeypatch.setattr(project_rpc, "project_entries", entries)
    token = force_sources.set(True)
    try:
        assert sections.read("entries", "RAS.001")["ok"]
        assert force_sources.get() is True
    finally:
        force_sources.reset(token)
    assert seen == [False]

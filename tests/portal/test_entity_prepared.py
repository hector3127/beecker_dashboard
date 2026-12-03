"""Entity projections preserve account/project contracts without file caches."""

from copy import deepcopy
from datetime import datetime
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import SheetSnapshot
from apps.ejecutivo import account_rpc, rpc
from apps.ejecutivo.services import account_view
from apps.portal.models import OperationalPreparation
from apps.portal.services import entity_prepared as entities
from apps.portal.services import operational_results as store
from apps.portal.services import portfolio_loader, project_loader
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.operational_pages import Memory
from core.data_cache import bump_revision
from core.exceptions import SheetsError
from tests.ejecutivo import project_sample_data as sample
from tests.ejecutivo.test_account_parity import DATA, TODAY, cell_value
from tests.ejecutivo.test_project_parity import (
    build_reader,
    load_project_entries,
)
from tests.portal.builders import make_project

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def local_sources(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    now = timezone.make_aware(datetime(TODAY.year, TODAY.month, TODAY.day, 12))
    monkeypatch.setattr(timezone, "now", lambda: now)
    monkeypatch.setattr(timezone, "localtime", lambda *a, **k: now)
    monkeypatch.setattr(timezone, "localdate", lambda *a, **k: TODAY)
    for name, rows in DATA["SHEETS"].items():
        SheetSnapshot.objects.create(
            name=name,
            rows=[[cell_value(v) for v in row] for row in rows],
            synced_at=timezone.now(),
        )
    SheetSnapshot.objects.create(
        name="__sheet_ids__",
        rows={name: i for i, name in enumerate(DATA["SHEETS"])},
        synced_at=timezone.now(),
    )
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


@pytest.fixture
def native_project(monkeypatch):
    reader = build_reader({})
    pid = sample.SCENARIOS[0][1]
    clockify = SimpleNamespace(
        load_project=lambda project_id, *a, **k: load_project_entries(
            project_id
        )
    )
    monkeypatch.setattr(store, "reader", lambda: reader)
    monkeypatch.setattr(store, "loader", lambda **k: clockify)
    return pid


def portfolio_stub(monkeypatch):
    result = {
        "projects": (make_project(),),
        "error": "",
        "loaded_at": timezone.now(),
    }
    monkeypatch.setattr(entities, "_portfolio", lambda: deepcopy(result))
    return result


def test_account_equals_native_and_reads_published_without_builder(monkeypatch):
    client = "ACME"
    expected = account_view.build_account_view(
        LocalSheets(), client, Memory(), TODAY
    )
    portfolio_stub(monkeypatch)
    result = entities.prepare(clients=[client], projects=[])
    assert result["ok"], result
    monkeypatch.setattr(
        entities, "_account", Mock(side_effect=AssertionError("Rebuild"))
    )
    assert account_rpc.get_account_view(client) == expected
    assert account_rpc.get_account_opportunities(client)["ok"]


def test_metadata_is_not_treated_as_a_sheet_and_source_order_is_preserved():
    reader = LocalSheets()
    assert reader.list_sheet_names() == list(DATA["SHEETS"])
    assert "__sheet_ids__" not in reader.list_sheet_names()
    assert reader.read_previews(reader.list_sheet_names(), 12, 21)


def test_unprepared_account_read_does_not_publish():
    assert account_rpc.get_account_view("Unprepared")["ok"]
    assert not OperationalPreparation.objects.exists()


def test_source_change_does_not_return_old_account(monkeypatch):
    portfolio_stub(monkeypatch)
    assert entities.prepare(clients=["A"], projects=[])["ok"]
    bump_revision()
    build = Mock(return_value={"ok": False, "error": "Current error"})
    monkeypatch.setattr(entities, "_account", build)
    assert account_rpc.get_account_view("A")["error"] == "Current error"
    build.assert_called_once_with("A")


def test_project_native_result_survives_storage(native_project, monkeypatch):
    expected = entities._project(native_project)
    assert expected.get("proyecto"), expected
    portfolio_stub(monkeypatch)
    assert entities.prepare(clients=[], projects=[native_project])["ok"]
    monkeypatch.setattr(
        entities, "_project", Mock(side_effect=AssertionError("Rebuild"))
    )
    assert rpc.get_executive_dashboard(native_project) == expected
    assert (
        project_loader.load_project_dashboard(native_project).data == expected
    )


def test_unprepared_project_is_local_and_not_published(native_project):
    assert rpc.get_executive_dashboard(native_project).get("proyecto")
    assert not OperationalPreparation.objects.exists()


def test_project_objects_are_not_mutated_between_reads(
    native_project, monkeypatch
):
    portfolio_stub(monkeypatch)
    entities.prepare(clients=[], projects=[native_project])
    first = rpc.get_executive_dashboard(native_project)
    first["proyecto"]["nombre"] = "Changed by caller"
    assert (
        rpc.get_executive_dashboard(native_project)["proyecto"].get("nombre")
        != "Changed by caller"
    )


def test_portfolio_restores_dataclasses_and_timestamp(monkeypatch):
    expected = portfolio_stub(monkeypatch)
    assert entities.prepare(clients=[], projects=[])["ok"]
    monkeypatch.setattr(
        entities, "_portfolio", Mock(side_effect=AssertionError("Rebuild"))
    )
    loaded = portfolio_loader.load_portfolio()
    assert loaded.projects == expected["projects"]
    assert loaded.loaded_at == expected["loaded_at"]


def test_time_entry_configuration_invalidates_portfolio_only(settings):
    old = store.identity("portfolio")
    account = store.identity("account", {"client": "A"})
    settings.TIME_ENTRY_SOURCE = "clockify"
    assert store.identity("portfolio") != old
    assert store.identity("account", {"client": "A"}) == account


def test_broken_portfolio_remains_an_error(monkeypatch):
    from apps.portal.services import portfolio_source

    monkeypatch.setattr(
        portfolio_source,
        "build_project_views",
        Mock(side_effect=SheetsError("Missing")),
    )
    result = portfolio_loader.load_portfolio()
    assert result.error and result.projects == ()
    assert not OperationalPreparation.objects.exists()


def test_generation_change_during_job_rolls_back_all(monkeypatch):
    def changed():
        bump_revision()
        return {"projects": (), "error": "", "loaded_at": timezone.now()}

    monkeypatch.setattr(entities, "_portfolio", changed)
    with pytest.raises(ValueError):
        entities.prepare(clients=["A"], projects=[])
    assert not OperationalPreparation.objects.exists()


def test_failed_same_inputs_cannot_replace_complete(monkeypatch):
    portfolio_stub(monkeypatch)
    assert entities.prepare(clients=["A"], projects=[])["ok"]
    previous = account_rpc.get_account_view("A")
    monkeypatch.setattr(
        entities, "_account", lambda _: {"ok": False, "error": "Partial"}
    )
    assert not entities.prepare(clients=["A"], projects=[])["ok"]
    assert account_rpc.get_account_view("A") == previous


def test_command_does_not_prepare_without_apply():
    call_command("prepare_entity_results", stdout=StringIO())
    assert not OperationalPreparation.objects.exists()


def test_account_api_enforces_scope_before_read(client, enforced, monkeypatch):
    build = Mock(return_value={"ok": True, "proyectos": []})
    monkeypatch.setattr(entities, "account", build)
    enforced("limited", scope=AccessScope.limited(accounts=["A"]))
    url = "/api/v1/screens/cuenta/"
    assert client.get(url, {"nombre": "Other"}).status_code == 404
    build.assert_not_called()
    assert client.get(url, {"nombre": "A"}).status_code == 200


def test_project_api_retains_whole_portfolio_permission(
    client, enforced, monkeypatch
):
    build = Mock(return_value={"proyecto": {"id": "P"}})
    monkeypatch.setattr(entities, "project", build)
    enforced("limited", scope=AccessScope.limited(accounts=["A"]))
    assert (
        client.get("/api/v1/screens/proyectos/P/ejecutivo/").status_code == 403
    )
    build.assert_not_called()


def test_original_plan_changes_remain_live_outside_project_projection(
    native_project, monkeypatch, client
):
    from datetime import timedelta

    from apps.portal.models import ProjectOriginalPlan

    portfolio_stub(monkeypatch)
    entities.prepare(clients=[], projects=[native_project])
    document = OperationalPreparation.objects.get(
        kind="project_base"
    ).document_id
    for revision in (1, 2):
        ProjectOriginalPlan.objects.create(
            project_id=native_project.upper(),
            revision=revision,
            finish=TODAY + timedelta(days=revision),
            actor="test",
        )
        response = client.get(
            f"/api/v1/screens/proyectos/{native_project}/ejecutivo/"
        )
        assert response.status_code == 200
        assert response.json()["data"]["planOriginal"]["revision"] == revision
        assert (
            OperationalPreparation.objects.get(kind="project_base").document_id
            == document
        )


def test_default_job_discovers_catalog_accounts_and_current_projects(
    monkeypatch,
):
    from apps.datastore.models import Client

    Client.objects.create(name="ACME", key="acme")
    portfolio_stub(monkeypatch)
    monkeypatch.setattr(store, "population", lambda: [{"id": "P"}])
    monkeypatch.setattr(
        entities, "_project", lambda pid: {"proyecto": {"id": pid}}
    )
    assert entities.prepare()["ok"]
    assert store.read("account", {"client": "ACME"})["ok"]
    assert (
        store.read("project_base", {"project_id": "P"})["proyecto"]["id"] == "P"
    )


def test_project_filter_metadata_uses_local_reader_without_factory(monkeypatch):
    from apps.dashboard import rpc as dashboard_rpc
    from apps.dashboard.services.filters import build_available_filters
    from apps.dashboard.services.record_reader import read_project_records

    reader = build_reader({})
    expected = dict(build_available_filters(read_project_records(reader)))
    monkeypatch.setattr(store, "reader", lambda: reader)
    monkeypatch.setattr(
        dashboard_rpc,
        "build_sheet_repository",
        Mock(side_effect=AssertionError("Factory")),
    )
    assert dashboard_rpc.get_available_filters() == expected


def test_monthly_account_hours_uses_local_reader_and_preserves_unknown(
    monkeypatch,
):
    from apps.portal.services import account_hours

    reader = object()
    monkeypatch.setattr(store, "reader", lambda: reader)
    monkeypatch.setattr(
        account_hours,
        "build_sheet_repository",
        Mock(side_effect=AssertionError("Factory")),
    )

    def catalog(candidate, year):
        assert candidate is reader
        return {}

    monkeypatch.setattr(account_hours, "project_catalog", catalog)
    monkeypatch.setattr(account_hours, "load_project_links", lambda _: {})
    result = account_hours.load_account_hours(
        "ACME", TODAY.year, start=TODAY, end=TODAY
    )
    assert result["partial"]
    assert result["totals"][0]["hours"] is None
    assert not OperationalPreparation.objects.exists()

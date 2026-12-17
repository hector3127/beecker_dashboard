"""Profitability source updates cannot invalidate the existing dashboard."""

from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import Client, ClientAlias, Project, SheetSnapshot
from apps.datastore.services.catalogs import build_catalogs
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.services import operational_results as reports
from apps.portal.services.financial_results import (
    identity as financial_identity,
)
from apps.profitability.models import Account, SourceSnapshot
from apps.profitability.sources import catalog, save_source
from core.data_cache import read_revision
from core.exceptions import DashboardError
from core.sheets.repository import GoogleSheetRepository
from core.sheets.store_read_cache import (
    SHEET_IDS_NAME,
    delete_snapshot,
    save_snapshot,
)
from tests.core.test_repository import build_service
from tests.datastore.test_catalogs import sample_sheets

pytestmark = pytest.mark.django_db


def test_client_updates_preserve_all_legacy_prepared_results(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    parameters = {"month": "2026-11"}
    kinds = ["capacity", "capacity_summary", "eva4", "facturability"]
    with reports.preparation_scope() as state:
        for kind in kinds:
            reports.stage(kind, parameters, {"confirmed": kind})
        reports.stage("ops_page", {}, {"confirmed": "ops_page"})
        reports.publish(state, read_revision())
    revision = read_revision()
    financial = financial_identity()
    save_snapshot("Clientes", [["Cliente"], ["Cuenta nueva"]])
    first_id = Account.objects.get().pk
    save_snapshot("Clientes", [["Cliente"], ["Cuenta Nueva"], ["Otra"]])
    assert Account.objects.get(key="cuenta nueva").pk == first_id
    assert SourceSnapshot.objects.get().revision == 2
    assert read_revision() == revision
    assert financial_identity() == financial
    assert Client.objects.count() == ClientAlias.objects.count() == 0
    assert not SheetSnapshot.objects.filter(name="Clientes").exists()
    for kind in kinds:
        assert reports.read(kind, parameters) == {"confirmed": kind}
    assert reports.read("ops_page") == {"confirmed": "ops_page"}
    save_snapshot("MPB", [["ID"], ["A1"]])
    assert read_revision() != revision
    assert reports.read("eva4", parameters) is None


def test_source_only_sync_preserves_legacy_sheet_metadata_and_revision():
    save_snapshot(SHEET_IDS_NAME, {"MPB": 12})
    revision = read_revision()
    rows = [["Cliente"], ["Cuenta nueva"]]
    repository = GoogleSheetRepository(
        build_service({"Clientes": rows}), "test-workbook"
    )
    assert sync_sheets(repository, ["Clientes"]) == ["Clientes"]
    assert read_revision() == revision
    assert SheetSnapshot.objects.get(name=SHEET_IDS_NAME).rows == {"MPB": 12}
    assert SourceSnapshot.objects.get().rows == rows
    assert Client.objects.count() == 0
    missing = GoogleSheetRepository(build_service({}), "test-workbook")
    assert sync_sheets(missing, ["Clientes"]) == []
    assert read_revision() == revision
    assert SourceSnapshot.objects.get().rows == rows
    assert SourceSnapshot.objects.get().error
    assert Account.objects.filter(active=True).count() == 1


def test_invalid_new_source_does_not_block_an_existing_sheet_sync():
    rows = [["Cliente"], ["Acme"]]
    save_source("Clientes", rows)
    source = {
        "Clientes": [["#REF!"]],
        "MPB": [["ID"], ["A1"]],
    }
    repository = GoogleSheetRepository(build_service(source), "test-workbook")
    assert sync_sheets(repository, source) == ["MPB"]
    assert SheetSnapshot.objects.get(name="MPB").rows == source["MPB"]
    assert SourceSnapshot.objects.get().rows == rows
    assert SourceSnapshot.objects.get().error
    assert SourceSnapshot.objects.get().revision == 2
    assert SheetSnapshot.objects.get(name=SHEET_IDS_NAME).rows == {"MPB": 1}
    save_source("Clientes", rows)
    assert SourceSnapshot.objects.get().revision == 3
    assert not SourceSnapshot.objects.get().error


def test_bad_import_does_not_replace_valid_module_source_or_accounts():
    rows = [["Cliente"], ["Acme"], ["acmé"], ["Beta"]]
    source = save_source("Clientes", rows)
    ids = dict(Account.objects.values_list("key", "pk"))
    revision = read_revision()
    for invalid in ([["#REF!"]], [["Otra columna"], ["X"]], [["Cliente"]]):
        with pytest.raises(DashboardError):
            save_source("Clientes", invalid)
    source.refresh_from_db()
    assert source.rows == rows and source.revision == 1
    assert dict(Account.objects.values_list("key", "pk")) == ids
    assert read_revision() == revision
    save_source("Clientes", rows)
    assert SourceSnapshot.objects.get().revision == 1
    delete_snapshot("Clientes")
    assert SourceSnapshot.objects.get().error
    assert dict(Account.objects.values_list("key", "pk")) == ids
    save_source("Clientes", [["Cliente"], ["Acme"]])
    assert not Account.objects.get(key="beta").active
    assert Account.objects.get(key="acme").pk == ids["acme"]
    assert read_revision() == revision


def test_catalog_uses_only_its_own_models_and_respects_account_scope():
    save_source("Clientes", [["Cliente"], ["Acme"], ["Beta"]])
    result = catalog(AccessScope.limited(accounts=["Acme"]))
    assert [row["name"] for row in result["accounts"]] == ["Acme"]
    assert result["accounts"][0]["external_id"] is None
    assert result["accounts"][0]["source_row"] == 2
    assert result["revision"] == 1
    assert Client.objects.count() == Project.objects.count() == 0


def test_isolation_command_restores_legacy_catalog_and_preserves_project_ids(
    tmp_path, monkeypatch
):
    sheets = sample_sheets()
    build_catalogs(sheets)
    original = dict(Client.objects.values_list("key", "pk"))
    projects = dict(Project.objects.values_list("internal_id", "client_id"))
    for name, rows in sheets.items():
        SheetSnapshot.objects.create(
            name=name, rows=rows, row_count=len(rows), synced_at=timezone.now()
        )
    rows = [
        ["Cliente"],
        ["Cuenta exclusiva de Rentabilidad"],
        ["Grupo Posadas"],
    ]
    SheetSnapshot.objects.create(
        name="Clientes",
        rows=rows,
        row_count=len(rows),
        synced_at=timezone.now(),
    )
    extra = Client.objects.create(key="cuenta exclusiva", name="Cuenta extra")
    ClientAlias.objects.create(key=extra.key, client=extra)
    revision = read_revision()
    monkeypatch.chdir(tmp_path)
    out = StringIO()
    call_command("isolate_profitability_sources", stdout=out)
    assert not Account.objects.exists()
    call_command("isolate_profitability_sources", apply=True, stdout=out)
    assert dict(Client.objects.values_list("key", "pk")) == original
    assert (
        dict(Project.objects.values_list("internal_id", "client_id"))
        == projects
    )
    assert not SheetSnapshot.objects.filter(name="Clientes").exists()
    assert Account.objects.count() == 2
    assert read_revision() == revision
    assert len(list((tmp_path / "tmp/backups").glob("*.json"))) == 1
    call_command("isolate_profitability_sources", apply=True, stdout=out)
    assert read_revision() == revision

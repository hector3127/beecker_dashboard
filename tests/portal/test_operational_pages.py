"""Prepared page contexts retain scope, native stages and typed values."""

from dataclasses import dataclass
from unittest.mock import patch

import pytest
from django.http import Http404
from django.test import RequestFactory

from apps.access.checks import Access, trust
from apps.access.scope import AccessScope
from apps.portal import schemas, views
from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_pages as pages
from apps.portal.services import operational_results as store
from apps.portal.services.eva1 import build_eva1_view
from apps.portal.services.eva2 import build_eva2_view
from apps.portal.services.eva_loader import Eva1Load, Eva2Load
from apps.portal.services.operational_codec import decode, encode
from apps.portal.services.operational_details import selection_parameters
from apps.portal.services.operations_summary import build_operations_summary
from core.data_cache import bump_revision
from tests.portal.test_eva1 import sample_rows
from tests.portal.test_eva2 import make_row

pytestmark = pytest.mark.django_db


def request(params=None, scope=None):
    value = trust(RequestFactory().get("/operativa/", params or {}))
    if scope is not None:
        value._access = Access(frozenset(), scope, True)
    return value


@pytest.fixture
def prepared_sources(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    aer = Eva1Load(build_eva1_view(sample_rows()[:2]), "")
    ixb = Eva2Load(
        build_eva2_view([make_row(deliveryManager="Laura", cliente="ACME")]), ""
    )
    monkeypatch.setattr(views, "load_eva1", lambda *args, **kw: aer)
    monkeypatch.setattr(views, "load_eva2", lambda *args, **kw: ixb)
    monkeypatch.setattr(
        "apps.portal.services.eva_loader.load_eva1", lambda *args, **kw: aer
    )
    monkeypatch.setattr(
        "apps.portal.services.eva_inventory_view.load_inventory_eva",
        lambda *args: {"extraction": object(), "eva": ixb.view},
    )
    monkeypatch.setattr(
        "apps.portal.services.account_options.load_account_profitability",
        lambda: {"accounts": [{"name": "ACME"}, {"name": "Globex"}]},
    )
    monkeypatch.setattr(views, "_scoped_eva4", lambda req: {"available": False})
    monkeypatch.setattr(
        "apps.portal.services.eva4.load_eva4", lambda: {"available": False}
    )
    monkeypatch.setattr(
        views,
        "operations_summary_data",
        lambda **kwargs: build_operations_summary([]),
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.legacy_capacity",
        lambda month: {
            "month": month,
            "available": 8,
            "base": 16,
            "consumed": 8,
            "pending": 0,
        },
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.aer_open_risks",
        lambda ids: {pid: 0 for pid in ids},
    )

    def investment(projects, **kwargs):
        return {
            "complete": True,
            "totals": {"operational": len(projects), "commercial": 0},
            "by_project": {
                p.project_id: {"operational": 1, "commercial": 0}
                for p in projects
            },
            "records": [{"project": p.project_id} for p in projects],
            "population": [
                {
                    "project_id": p.project_id,
                    "name": p.name,
                    "client": p.client,
                    "service": p.service,
                    "manager": p.manager,
                }
                for p in projects
            ],
        }

    def history(manager, projects):
        value = {
            "complete": True,
            "monthly": [{"label": "Nov 2026", "total": 4}],
            "monthly_has_data": True,
        }
        if store.draft() is not None:
            store.stage(
                "manager_history",
                {"manager": manager, **selection_parameters(projects)},
                value,
            )
        return value

    monkeypatch.setattr(
        "apps.portal.services.operational_sources.tagged_investment", investment
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.manager_monthly_history",
        history,
    )
    return aer, ixb


def test_schema_codec_restores_properties_and_blocks_unknown_types():
    value = schemas.PortfolioSummary(3, 1, schemas.HealthCount(1, 1, 1), 33)
    restored = decode(encode(value))
    assert restored == value and isinstance(restored, schemas.PortfolioSummary)
    assert restored.health.total == 3
    with pytest.raises(ValueError, match="Unknown operational schema"):
        decode(["schema", ["os.system", ["dict", []]]])

    @dataclass
    class Unregistered:
        value: int

    with pytest.raises(ValueError, match="Unsupported"):
        encode(Unregistered(1))


def test_prepared_page_does_not_touch_file_backend_or_recalculate(
    prepared_sources,
):
    assert pages.prepare_pages()["ok"]
    with (
        patch("django.core.cache.cache.get", side_effect=AssertionError),
        patch("django.core.cache.cache.set", side_effect=AssertionError),
        patch("django.core.cache.cache.get_many", side_effect=AssertionError),
        patch.object(pages, "_compose", side_effect=AssertionError),
    ):
        value = views.operativa_context(request())
        block = views.operativa_block_context(request({"bloque": "eva3"}))
    assert not value["loading"] and not value["pending_blocks"]
    assert isinstance(value["summary"], schemas.PortfolioSummary)
    assert block["refresh_block"] == "eva3"
    assert value["summary"] == block["summary"]


def test_arbitrary_filter_is_readonly_and_does_not_mutate_default(
    prepared_sources,
):
    pages.prepare_pages()
    before = OperationalPreparation.objects.count()
    full = pages.snapshot(request())
    filtered = views.operativa_context(request({"cuenta": "Globex"}))
    assert [p.project_id for p in filtered["project_details"]] == ["AER.003"]
    assert list(filtered["investment"]["by_project"]) == ["AER.003"]
    assert OperationalPreparation.objects.count() == before
    assert pages.snapshot(request()) == full


def test_scope_is_applied_before_counts_and_investment_and_options(
    prepared_sources,
):
    pages.prepare_pages()
    value = pages.context(
        request(scope=AccessScope.limited(accounts=["Globex"]))
    )
    assert value["portfolio_total"] == 1
    assert value["summary"].in_progress == 1
    assert value["clients"] == ["Globex"]
    assert list(value["investment"]["by_project"]) == ["AER.003"]


def test_parameters_avoid_filter_separator_collision_and_scope_collision(
    prepared_sources,
):
    assert pages.parameters(
        request({"servicio": "a|b", "cuenta": "c"})
    ) != pages.parameters(request({"servicio": "a", "cuenta": "b|c"}))
    assert pages.parameters(request({"proyectos": "B,a"})) == pages.parameters(
        request({"proyectos": "a,b,a"})
    )
    assert pages.parameters(request()) != pages.parameters(
        request(scope=AccessScope.limited(projects=["A"]))
    )


def test_manager_stages_read_prepared_base_and_keep_scope(prepared_sources):
    pages.prepare_pages()
    with patch.object(views, "_dm_base", side_effect=AssertionError):
        base, extra, history = views.dm_state(
            "laura", "base", AccessScope.everything()
        )
    assert isinstance(base["detail"], schemas.ManagerDetail)
    assert extra["investment"]["complete"] and history["complete"]
    scope = AccessScope.limited(accounts=["Globex"])
    base, extra, history = views.dm_state("laura", "inv", scope)
    assert list(base["sources"]) == ["AER.003"]
    assert list(extra["investment"]["by_project"]) == ["AER.003"]
    with pytest.raises(Http404):
        views.dm_state(
            "laura", "base", AccessScope.limited(accounts=["Hidden"])
        )


def test_empty_stage_does_not_build_missing_manager(prepared_sources):
    with patch.object(views, "_dm_base", side_effect=AssertionError):
        assert views.dm_state("laura", "", AccessScope.everything()) == (
            None,
            None,
            None,
        )


def test_partial_new_generation_does_not_show_old_page_as_fresh(
    prepared_sources, monkeypatch
):
    pages.prepare_pages()
    bump_revision()
    aer, ixb = prepared_sources
    monkeypatch.setattr(
        views,
        "load_eva2",
        lambda *args, **kwargs: Eva2Load(ixb.view, "Azure pendiente"),
    )
    value = pages.context(request())
    assert "Azure pendiente" in value["source_errors"]
    assert value["pending_blocks"] and value["async_operativa"]


def test_memory_isolated_and_cleans_up_after_failure(prepared_sources):
    with pytest.raises(ValueError):
        with pages.composition() as memory:
            memory.set("x", {"nested": [1]})
            copied = memory.get("x")
            copied["nested"].append(2)
            assert memory.get("x")["nested"] == [1]
            raise ValueError("stop")
    assert not pages.active()
    with pages.composition() as memory:
        assert memory.get("x") is None


def test_job_lock_prevents_duplicate_page_preparation(prepared_sources):
    from apps.datastore.services.locks import sync_lock

    with sync_lock("operational:pages", 7200):
        assert not pages.prepare_pages()["ok"]


def test_command_does_not_write_without_apply(prepared_sources):
    from django.core.management import call_command

    with patch.object(pages, "prepare_pages", side_effect=AssertionError):
        call_command("prepare_operational_pages")
    assert not OperationalPreparation.objects.exists()


def test_existing_manager_warmer_reads_prepared_stages_without_file_backend(
    prepared_sources,
):
    from core.management.commands.warm_cache import warm_delivery_managers

    pages.prepare_pages()
    with patch("django.core.cache.cache.get", side_effect=AssertionError):
        assert warm_delivery_managers() == {"ok": True, "error": ""}


def test_api_reads_scoped_context_and_keeps_team_totals_private(
    client, enforced, prepared_sources
):
    pages.prepare_pages()
    enforced(
        "limited",
        caps=frozenset({"view_operations"}),
        scope=AccessScope.limited(accounts=["Globex"]),
    )
    response = client.get("/api/v1/screens/operativa/")
    assert response.status_code == 200, response.content
    value = response.json()["data"]
    assert [p["id"] for p in value["project_details"]] == ["AER.003"]
    assert value["capacity"] is None and value["billing"] is None
    assert value["eva"]["eva1"] is None and value["eva"]["eva3"] is None
    assert value["options"]["clients"] == ["Globex"]


def test_api_permissions_are_checked_before_prepared_data(
    client, enforced, prepared_sources
):
    enforced("no-operations", caps=frozenset({"view_costs"}))
    with (
        patch.object(pages, "snapshot", side_effect=AssertionError),
        patch.object(pages, "manager_state", side_effect=AssertionError),
    ):
        assert client.get("/api/v1/screens/operativa/").status_code == 403
        assert (
            client.get("/api/v1/screens/delivery-managers/laura/").status_code
            == 403
        )


def test_manager_api_keeps_stages_rows_and_no_visibility_404(
    client, enforced, prepared_sources
):
    pages.prepare_pages()
    enforced("full", caps=frozenset({"view_operations"}))
    response = client.get(
        "/api/v1/screens/delivery-managers/laura/", {"bloque": "horas"}
    )
    assert response.status_code == 200, response.content
    assert response.json()["data"]["hours"]["state"] == "ready"
    enforced(
        "limited",
        caps=frozenset({"view_operations"}),
        scope=AccessScope.limited(accounts=["Globex"]),
    )
    value = client.get(
        "/api/v1/screens/delivery-managers/laura/", {"bloque": "inv"}
    ).json()["data"]
    assert [row["project_id"] for row in value["rows"]] == ["AER.003"]
    enforced(
        "hidden",
        caps=frozenset({"view_operations"}),
        scope=AccessScope.limited(accounts=["Hidden"]),
    )
    assert (
        client.get("/api/v1/screens/delivery-managers/laura/").status_code
        == 404
    )

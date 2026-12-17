"""Proyectos nuevos: identidad desde reportes, sin inventar horas ni cruces."""

from datetime import date
from unittest.mock import Mock, patch

import pytest
from django.utils import timezone

from apps.clockify.exceptions import ClockifyRequestError
from apps.clockify.services.clockify_client import ClockifyProject
from apps.datastore.models import ClockifyMonthSync, ClockifyTimeEntry, SyncRun
from apps.datastore.services.clockify_catalog import include_report_projects
from apps.portal.services.inventory_clockify import extract_hours
from apps.portal.services.summary_inventory import (
    extract_summaries,
    inventory_rows,
)

pytestmark = pytest.mark.django_db
CUT = date(2026, 11, 26)


@pytest.fixture
def stored(settings):
    settings.CLOCKIFY_STORE_ENABLED = True
    settings.CLOCKIFY_WORKSPACE_ID = "workspace"
    for key, day, hours, billable in [
        ("before19", 19, 0.25, True),
        ("before23", 23, 0.25, True),
        ("in_scope", 24, 1.5, True),
        ("non_billable", 25, 2, False),
    ]:
        ClockifyTimeEntry.objects.create(
            entry_id=key,
            project_id="new-provider",
            project_name="AEC.003",
            entry_date=date(2026, 11, day),
            month=date(2026, 11, 1),
            start=f"2026-11-{day:02}T16:00:00Z",
            duration_seconds=int(hours * 3600),
            billable=billable,
            task_name="General_S1",
        )


def mark_month():
    ClockifyMonthSync.objects.create(
        month=date(2026, 11, 1),
        entries_count=4,
        total_seconds=14400,
        synced_at=timezone.now(),
        run=SyncRun.objects.create(kind="test"),
    )


def metric():
    return {
        "idProyecto": "AEC.003_S1",
        "business_base": "AEC.003",
        "scope": "S1",
        "summary_scope": "S1",
        "scope_aliases": ["S1"],
        "fechaInicio": "2026-11-24",
        "fechaFin": "2026-12-08",
        "budget": 252,
        "source_issues": [],
        "burn": None,
    }


def test_new_project_uses_stored_report_when_detail_denies_access(stored):
    mark_month()
    official = [ClockifyProject("other", "AMK.001")]
    projects = include_report_projects(official, "workspace")
    row = metric()
    with patch(
        "apps.portal.services.inventory_clockify.ClockifyClient"
    ) as factory:
        client = factory.return_value
        client.fetch_detailed_report_counted.side_effect = ClockifyRequestError(
            "403"
        )
        result = extract_hours(
            {"rows": [row]}, projects, "workspace", frozenset(), CUT
        )
    assert [p.project_id for p in official] == ["other"]
    assert row["clockify_project_id"] == "new-provider"
    assert row["burn"] == 1.5 and row["etc"] == 250.5
    assert row["avance"] == pytest.approx(1.5 / 252 * 100)
    assert not row["hours_pending"] and row["source_issues"] == []
    assert result["clockify_failures"] == []
    assert result["clockify_local_fallbacks"] == [
        {"project_id": "new-provider", "month": "2026-11-01"}
    ]
    client.fetch_detailed_report_counted.assert_called_once()
    client.list_project_tasks.assert_not_called()


def test_unsynchronized_report_does_not_turn_partial_entries_into_a_total(
    stored,
):
    row = metric()
    projects = include_report_projects([], "workspace")
    with patch(
        "apps.portal.services.inventory_clockify.ClockifyClient"
    ) as factory:
        factory.return_value.fetch_detailed_report_counted.side_effect = (
            ClockifyRequestError("403")
        )
        result = extract_hours(
            {"rows": [row]}, projects, "workspace", frozenset(), CUT
        )
    assert row["burn"] is None
    assert result["clockify_failures"] == ["new-provider"]
    assert "clockify_extraction_failed" in row["source_issues"]


def test_foreign_workspace_and_duplicate_codes_never_guess_a_link(stored):
    assert include_report_projects([], "foreign") == []
    ClockifyTimeEntry.objects.create(
        entry_id="duplicate",
        project_id="another-provider",
        project_name="AEC.003",
        month=date(2026, 11, 1),
        duration_seconds=900,
    )
    row = metric()
    with patch(
        "apps.portal.services.inventory_clockify.ClockifyClient"
    ) as factory:
        extract_hours(
            {"rows": [row]},
            include_report_projects([], "workspace"),
            "workspace",
            frozenset(),
            CUT,
        )
    assert "clockify_project_id" not in row and row["burn"] is None
    assert row["source_issues"] == ["clockify_mapping_or_range_pending"]
    factory.return_value.fetch_detailed_report_counted.assert_not_called()


@pytest.fixture
def gateway():
    gateway = Mock()
    client = gateway.create_client.return_value
    client.list_summary_projects.return_value = [
        {
            "id": "azure",
            "name": "AEC.003",
            "description": (
                "SPRINT 1\nNombre del proyecto: Captura de peso\n"
                "Empresa: Aeromexico Cargo\nDelivery Manager: Brandon Sotelo\n"
                "Fecha de inicio: 24/11/2026\n"
                "Fecha estimada de fin: 08/12/2026\n"
                "Horas: 252\nTipo de servicio: IXB"
            ),
        }
    ]
    client.get_iteration_tree.return_value = {
        "name": "General_S1",
        "children": [
            {
                "name": "Discovery_S1",
                "attributes": {
                    "startDate": "2026-11-24",
                    "finishDate": "2026-12-08",
                },
            }
        ],
    }
    client.list_eva_work_items.return_value = []
    return gateway


@pytest.mark.parametrize("catalog_denied", [False, True])
def test_daily_inventory_links_report_projects_and_preserves_local_fallback(
    stored, gateway, catalog_denied
):
    mark_month()
    with (
        patch(
            "apps.portal.services.summary_inventory.AzureDevOpsGateway",
            return_value=gateway,
        ),
        patch(
            "apps.portal.services.summary_inventory.ClockifyClient"
        ) as catalog,
        patch(
            "apps.portal.services.inventory_clockify.ClockifyClient"
        ) as detail,
        patch(
            "apps.portal.services.summary_inventory.timezone.localdate",
            return_value=CUT,
        ),
    ):
        catalog.return_value.list_projects.return_value = []
        if catalog_denied:
            catalog.return_value.list_projects.side_effect = (
                ClockifyRequestError("403")
            )
        detail.return_value.fetch_detailed_report_counted.side_effect = (
            ClockifyRequestError("403")
        )
        run = extract_summaries()
    source = run.evaazuresource_set.get()
    row = source.evascopesnapshot_set.get().row["eva_metrics"]
    evidence = source.resolved_payload()["summary"]["eva_evidence"]
    assert row["clockify_project_id"] == "new-provider"
    assert row["burn"] == 1.5 and row["etc"] == 250.5
    assert run.metrics["hours_pending_blocks"] == 0
    assert evidence["clockify_mapping"] == {"S1": "new-provider"}
    assert evidence["clockify_local_fallbacks"] == [
        {
            "project_id": "new-provider",
            "month": "2026-11-01",
        }
    ]


def test_fresh_current_month_avoids_remote_hour_requests(stored, gateway):
    mark_month()
    SyncRun.objects.update(status="ok")
    with (
        patch(
            "apps.portal.services.summary_inventory.AzureDevOpsGateway",
            return_value=gateway,
        ),
        patch(
            "apps.portal.services.summary_inventory.ClockifyClient"
        ) as catalog,
        patch(
            "apps.portal.services.inventory_clockify.ClockifyClient"
        ) as detail,
        patch(
            "apps.portal.services.summary_inventory.timezone.localdate",
            return_value=CUT,
        ),
    ):
        catalog.return_value.list_projects.return_value = []
        detail.return_value.fetch_detailed_report_counted.side_effect = (
            AssertionError("fresh month downloaded again")
        )
        run = extract_summaries()
    assert run.metrics["clockify_requests"] == 0
    evidence = run.evaazuresource_set.get().resolved_payload()["summary"][
        "eva_evidence"
    ]
    assert evidence["clockify_local_fallbacks"] == []
    assert (
        run.evaazuresource_set.get()
        .evascopesnapshot_set.get()
        .row["eva_metrics"]["burn"]
        == 1.5
    )


def test_replay_recovers_old_missing_link_without_any_provider_calls(
    stored, gateway
):
    with patch(
        "apps.portal.services.summary_inventory.AzureDevOpsGateway",
        return_value=gateway,
    ):
        previous = extract_summaries(with_eva=False)
    source = previous.evaazuresource_set.get()
    source.payload = source.resolved_payload()
    source.payload["summary"]["eva_evidence"] = {
        "observed_date": CUT.isoformat(),
        "azure_ok": True,
        "work_items": [],
        "clockify_mapping": {"S1": None},
        "clockify_dedicated": {"S1": False},
    }
    source.save()
    snapshot = source.evascopesnapshot_set.get()
    snapshot.row.update(
        eva_metrics=metric(),
        metrics_observed_date=CUT.isoformat(),
    )
    snapshot.save()
    with (
        patch(
            "apps.portal.services.summary_inventory.AzureDevOpsGateway",
            side_effect=AssertionError("Azure request"),
        ),
        patch(
            "apps.portal.services.summary_inventory.ClockifyClient",
            side_effect=AssertionError("Clockify request"),
        ),
        patch(
            "apps.portal.services.summary_inventory.timezone.localdate",
            return_value=CUT,
        ),
    ):
        # Actualizar sólo Clockify también recupera un vínculo ausente en
        # un inventario ya publicado; nunca depende de una edición manual.
        _, pending = inventory_rows("AEC.003", cut=CUT, eva_active=True)
        assert pending[0]["eva_metrics"]["burn"] is None
        mark_month()
        _, recovered = inventory_rows("AEC.003", cut=CUT, eva_active=True)
        assert recovered[0]["eva_metrics"]["burn"] == 1.5
        assert (
            recovered[0]["eva_metrics"]["clockify_mapping_origin"]
            == "stored_catalog_or_report"
        )
        snapshot.refresh_from_db()
        assert "clockify_project_id" not in snapshot.row["eva_metrics"]
        replay = extract_summaries(from_local=True)
        _, rows = inventory_rows("AEC.003", cut=CUT, eva_active=True)
    assert replay.metrics["reprocessed_from"] == previous.pk
    assert (
        replay.metrics["source_observed_at"]
        == previous.metrics["source_observed_at"]
    )
    assert len(rows) == 1
    assert rows[0]["eva_metrics"]["burn"] == 1.5
    assert rows[0]["eva_metrics"]["etc"] == 250.5
    evidence = replay.evaazuresource_set.get().resolved_payload()["summary"][
        "eva_evidence"
    ]
    assert evidence["clockify_mapping"] == {"S1": "new-provider"}
    source.refresh_from_db()
    assert source.payload["summary"]["eva_evidence"]["clockify_mapping"] == {
        "S1": None
    }

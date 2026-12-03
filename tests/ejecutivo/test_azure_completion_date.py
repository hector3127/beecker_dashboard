"""Fecha de cierre completa, por bloque y sin confundir modificaciones."""

import pytest
from django.utils import timezone

from apps.datastore.models import AzureProject, AzureWorkItem
from apps.ejecutivo.services.azure_completion_date import block_completion_date
from tests.ejecutivo.test_summary_project import block as block

pytestmark = pytest.mark.django_db


def epic(identifier, state="Closed", scope="S1", **dates):
    return {
        "id": identifier,
        "fields": {
            "System.Id": identifier,
            "System.WorkItemType": "Epic",
            "System.State": state,
            "System.IterationPath": f"SBM.P.012\\General_{scope}",
            "System.ChangedDate": "2026-11-17T19:37:24Z",
            **dates,
        },
    }


def save_evidence(block, items):
    block.row["eva_metrics"] = {
        "closed": True,
        "closure_confirmed": True,
        "scope_aliases": ["S1"],
    }
    block.source.payload = {"summary": {"eva_evidence": {"work_items": items}}}
    block.source.save(update_fields=["payload"])


def test_latest_epic_terminal_date_with_local_timezone_and_exact_scope(block):
    save_evidence(
        block,
        [
            epic(
                1,
                **{"Microsoft.VSTS.Common.ClosedDate": "2026-11-10T02:02:42Z"},
            ),
            epic(
                2,
                state="Resolved",
                **{
                    "Microsoft.VSTS.Common.StateChangeDate": (
                        "2026-11-10T01:50:29Z"
                    )
                },
            ),
            epic(
                3,
                scope="S10",
                **{"Microsoft.VSTS.Common.ClosedDate": "2026-12-01T00:00:00Z"},
            ),
        ],
    )
    assert block_completion_date(block) == "2026-11-09"


def test_changed_date_and_missing_one_epic_do_not_invent_closure_date(block):
    save_evidence(
        block,
        [
            epic(1),
            epic(
                2,
                **{"Microsoft.VSTS.Common.ClosedDate": "2026-11-10T02:02:42Z"},
            ),
        ],
    )
    assert block_completion_date(block) is None


def test_panel_date_requires_same_published_state_path_and_version(block):
    item = epic(1)
    save_evidence(block, [item])
    project = AzureProject.objects.create(
        name=block.source.name, synced_at=timezone.now()
    )
    detail = AzureWorkItem.objects.create(
        project=project,
        kind="panel",
        position=0,
        work_item_id=1,
        payload={
            "fields": {
                **item["fields"],
                "Microsoft.VSTS.Common.ClosedDate": "2026-11-10T02:02:42Z",
            }
        },
    )
    assert block_completion_date(block) == "2026-11-09"
    detail.payload["fields"]["System.ChangedDate"] = "2026-11-20T00:00:00Z"
    detail.save(update_fields=["payload"])
    assert block_completion_date(block) is None


def test_open_project_has_no_closure_date(block):
    save_evidence(
        block,
        [
            epic(
                1,
                **{"Microsoft.VSTS.Common.ClosedDate": "2026-11-10T02:02:42Z"},
            )
        ],
    )
    block.row["eva_metrics"]["closed"] = False
    assert block_completion_date(block) is None

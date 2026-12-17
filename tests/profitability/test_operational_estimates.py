"""Operational imports preserve source history, ambiguity and legacy reports."""

from copy import deepcopy

import pytest

from apps.access.scope import AccessScope
from apps.datastore.models import Client, ClientAlias, SheetSnapshot
from apps.datastore.services.sheet_sync import sync_sheets
from apps.portal.services import operational_results
from apps.profitability.models import (
    OperationalEstimateImport,
    OperationalEstimateRow,
    SourceSnapshot,
)
from apps.profitability.operational_estimates import (
    NAME,
    account_estimates,
    import_estimates,
)
from apps.profitability.sources import unavailable
from core.data_cache import read_revision
from core.exceptions import DashboardError
from core.sheets.repository import GoogleSheetRepository
from tests.core.test_repository import build_service

pytestmark = pytest.mark.django_db
URL = "/api/v1/profitability/operational-estimates/"
HEADERS = [
    "Project ID",
    "Client",
    "Project Name",
    "Budget",
    "Burn",
    ".000 Ops",
    ".000 Com",
    ".000 PRD",
    "ETC",
    "Plan Start",
    "Plan Finish ",
    "Actual Start",
    "Actual Finish",
    "Stage",
    "Versión Calculadora",
]


def source_row(pid="AMK.015", **overrides):
    data = dict(
        zip(
            HEADERS,
            [
                pid,
                "Aramark",
                "Rindegastos",
                1006,
                24,
                0,
                0,
                0,
                982,
                "05/10/2026",
                "19/01/2027",
                "05/10/2026",
                "",
                "Discovery",
                5.1,
            ],
            strict=True,
        )
    )
    data.update(overrides)
    return [data[h] for h in HEADERS]


def get_project(account="Aramark", pid="AMK.015"):
    return account_estimates(account, pid)["projects"][0]


def test_import_is_atomic_versioned_and_does_not_invalidate_legacy(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    with operational_results.preparation_scope() as draft:
        operational_results.stage(
            "facturability", {"month": "2026-12"}, {"ok": True}
        )
        operational_results.publish(draft, read_revision())
    revision = read_revision()
    rows = [HEADERS, source_row()]
    import_estimates(rows)
    import_estimates(rows)
    assert OperationalEstimateImport.objects.count() == 1
    assert OperationalEstimateRow.objects.count() == 1
    changed = deepcopy(rows)
    changed[1][3] = 1100
    import_estimates(changed)
    assert OperationalEstimateImport.objects.count() == 2
    assert OperationalEstimateImport.objects.get(revision=1).rows == rows
    assert get_project()["values"]["budget_hours"] == 1100
    assert get_project()["baseline_approved"] is None
    assert read_revision() == revision
    assert operational_results.read("facturability", {"month": "2026-12"}) == {
        "ok": True
    }
    assert not SheetSnapshot.objects.filter(name=NAME).exists()
    assert not Client.objects.exists()


def test_duplicate_id_is_pending_even_across_accounts_or_versions():
    import_estimates(
        [
            HEADERS,
            source_row(),
            source_row(**{"Versión Calculadora": 6}),
            source_row("OTHER"),
            source_row("OTHER", Client="Other account"),
        ]
    )
    p = get_project()
    assert p["pending"] and p["values"] is None
    assert [r["row"] for r in p["rows"]] == [2, 3]
    assert get_project(pid="OTHER")["values"] is None


def test_missing_hours_and_dates_do_not_become_zero_or_block_valid_budget():
    import_estimates(
        [
            HEADERS,
            source_row(
                **{
                    "Actual Start": "#REF!",
                    ".000 Ops": "",
                    ".000 Com": 0,
                    "Burn": "#N/A",
                    "ETC": -20,
                }
            ),
        ]
    )
    p = get_project()
    assert p["values"]["actual_start"] is None
    assert p["pending"]
    assert p["values"]["burn_hours"] is None
    assert p["values"]["investment_ops_hours"] is None
    assert p["values"]["investment_commercial_hours"] == 0
    assert p["values"]["budget_hours"] == 1006
    assert p["values"]["balance_hours"] == -20
    assert any(i["reason"] == "source_error" for i in p["rows"][0]["issues"])


def test_native_dates_and_2026_scope_preserve_old_rows_but_not_old_output():
    import_estimates(
        [
            HEADERS,
            source_row(**{"Plan Start": 46300}),
            source_row(
                "OLD",
                **{
                    "Plan Start": "01/01/2024",
                    "Plan Finish ": "01/02/2024",
                    "Actual Start": "01/01/2024",
                    "Actual Finish": "01/02/2024",
                },
            ),
        ]
    )
    assert get_project()["values"]["plan_start"] == "2026-10-05"
    assert OperationalEstimateRow.objects.count() == 2
    assert account_estimates("Aramark", "OLD")["projects"] == []


@pytest.mark.parametrize("invalid", [[], [["#REF!"]], [HEADERS]])
def test_invalid_source_keeps_previous_valid_observation(invalid):
    rows = [HEADERS, source_row()]
    import_estimates(rows)
    with pytest.raises(DashboardError):
        import_estimates(invalid)
    assert SourceSnapshot.objects.get(pk=NAME).rows == rows
    assert OperationalEstimateImport.objects.count() == 1


def test_source_failure_never_silently_uses_stale_current_values():
    rows = [HEADERS, source_row()]
    import_estimates(rows)
    unavailable(NAME, "#REF! pendiente")
    result = account_estimates("Aramark")
    assert not result["available"] and result["projects"] == []
    assert result["source"]["error"]
    import_estimates(rows)
    assert get_project()["values"]["budget_hours"] == 1006
    assert OperationalEstimateImport.objects.count() == 2


def test_source_sync_uses_own_tables_and_invalid_import_does_not_block_mpb():
    rows = [HEADERS, source_row()]
    r = GoogleSheetRepository(build_service({NAME: rows}), "book")
    revision = read_revision()
    assert sync_sheets(r, [NAME]) == [NAME]
    assert read_revision() == revision
    assert get_project()["values"]["budget_hours"] == 1006
    r = GoogleSheetRepository(
        build_service({NAME: [["#REF!"]], "MPB": [["ID"], ["P"]]}), "book"
    )
    assert sync_sheets(r, [NAME, "MPB"]) == ["MPB"]
    assert SheetSnapshot.objects.get(name="MPB").rows == [["ID"], ["P"]]
    assert SourceSnapshot.objects.get(pk=NAME).error
    assert OperationalEstimateImport.objects.count() == 1


def test_account_and_project_ids_require_exact_matches_or_existing_aliases():
    import_estimates([HEADERS, source_row()])
    assert account_estimates("Aramark Mexico")["projects"] == []
    assert account_estimates("Aramark", "AMK.015_CR")["projects"] == []
    account = Client.objects.create(name="Aramark", key="aramark")
    for alias in ("aramark", "aramark mexico"):
        ClientAlias.objects.create(key=alias, client=account, manual=True)
    assert get_project("Aramark Mexico")["values"]["budget_hours"] == 1006


def test_api_enforces_capability_and_scope_and_does_not_expose_other_rows(
    client, enforced
):
    import_estimates([HEADERS, source_row(), source_row("B", Client="Beta")])
    enforced(
        "allowed",
        caps={"view_costs"},
        scope=AccessScope.limited(accounts=["Aramark"]),
    )
    data = client.get(URL, {"nombre": "Aramark"}).json()["data"]
    assert [p["id"] for p in data["projects"]] == ["AMK.015"]
    assert client.get(URL, {"nombre": "Beta"}).status_code == 403
    assert (
        client.get(URL, {"nombre": "Aramark", "id": "B"}).json()["data"][
            "projects"
        ]
        == []
    )
    assert client.get(URL).status_code == 400
    enforced("blocked")
    assert client.get(URL, {"nombre": "Aramark"}).status_code == 403

"""Prepared comparisons preserve unknowns, exact scopes and legacy data."""

from copy import deepcopy
from datetime import date

import pytest
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import ClockifyMonthSync, SyncRun
from apps.profitability import controls
from apps.profitability.models import ControlSnapshot
from apps.profitability.operational_estimates import import_estimates
from core.data_cache import read_revision
from tests.profitability.test_operational_estimates import HEADERS, source_row

pytestmark = pytest.mark.django_db
URL = "/api/v1/profitability/control/"


def row(pid="AMK.015", account="Aramark", budget=100, hours=120):
    return {
        "id": pid,
        "account": account,
        "budget": budget,
        "hours_complete": True,
        "cost_complete": True,
        "issues": [],
        "ledger": [{"entry_id": "entry-1", "hours": hours, "cost": hours * 10}],
    }


@pytest.mark.parametrize(
    ("budget", "hours", "complete", "percent", "remaining", "overrun"),
    [
        (100, 120, True, 120, -20, 20),
        (100, 60, True, 60, 40, 0),
        (0, 20, True, None, -20, 20),
        (100, None, True, None, None, None),
        (None, 20, True, None, None, None),
        (100, 20, False, None, None, None),
    ],
)
def test_comparison_requires_coverage(
    budget, hours, complete, percent, remaining, overrun
):
    assert controls.compare(budget, hours, complete) == {
        "percent": percent,
        "remaining": remaining,
        "overrun": overrun,
    }


def test_shared_entries_count_once_and_conflicts_stay_partial():
    first, second = row(), row("AMK.016")
    result = controls.rollup([first, second])
    assert result["budget"] == 200
    assert result["hours"] == 120 and result["cost"] == 1200
    assert result["entries"] == 1 and result["percent"] == 60
    second["ledger"][0]["cost"] = 1300
    result = controls.rollup([first, second])
    assert result["entry_conflicts"] == 1
    assert result["percent"] is None and not result["cost_complete"]
    # Conflicting observations cannot turn into confirmed zero consumption.
    assert result["hours"] is None and result["cost"] is None


@pytest.mark.parametrize(
    "other", ["amk.015", "AMK.015_S1", "AMK.015_CR", "AMK.015_CR2"]
)
def test_duplicate_or_nested_budgets_not_added(other):
    result = controls.rollup([row(), row(other)])
    assert result["budget"] is None and result["percent"] is None
    assert result["overlap_ids"]


def test_unknown_budget_does_not_make_known_subset_complete():
    first, second = row(), row("AMK.016", budget=None)
    result = controls.rollup([first, second])
    assert result["hours"] == 120 and result["budget"] == 100
    assert result["budget_projects"] == 1 and result["projects"] == 2
    assert not result["hours_complete"] and result["percent"] is None


@pytest.fixture
def source(monkeypatch, settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-01-31T23:00:00-06:00"
    import_estimates([HEADERS, source_row(**{"Plan Start": "01/01/2026"})])
    run = SyncRun.objects.create(kind="clockify", status="ok")
    ClockifyMonthSync.objects.create(
        month=date(2026, 1, 1),
        entries_count=1,
        total_seconds=432000,
        synced_at=timezone.now(),
        run=run,
    )
    monkeypatch.setattr(
        controls,
        "project_evidence",
        lambda pid, account: ({"entry_metadata_version": 2}, ""),
    )
    monkeypatch.setattr(
        controls,
        "estimate_project",
        lambda *args, **kwargs: {
            "available": True,
            "complete": True,
            "hours": 120,
            "cost": 1200,
            "entries": row()["ledger"],
        },
    )


def test_preparation_is_idempotent_and_invalidates_only_own_report(source):
    revision = read_revision()
    first = controls.prepare()
    assert controls.prepare().pk == first.pk
    assert ControlSnapshot.objects.count() == 1
    result = controls.report(AccessScope.everything())
    assert result["available"] and result["totals"]["hours"] == 120
    assert result["totals"]["remaining"] == 886
    assert "ledger" not in result["rows"][0]
    import_estimates(
        [HEADERS, source_row(Budget=1100, **{"Plan Start": "01/01/2026"})]
    )
    assert not controls.report(AccessScope.everything())["available"]
    assert controls.prepare().pk != first.pk
    assert read_revision() == revision


def test_pre_2026_scope_not_compared_to_partial_2026_hours(source):
    import_estimates([HEADERS, source_row(**{"Plan Start": "01/01/2025"})])
    controls.prepare()
    result = controls.report(AccessScope.everything())
    assert result["totals"]["hours"] == 120
    assert result["totals"]["percent"] is None
    assert any(i["code"] == "hours_partial" for i in result["issues"])
    assert not any(i["code"] == "rates_partial" for i in result["issues"])


def test_overrun_is_actionable_and_rates_point_to_correct_source(
    source, monkeypatch
):
    import_estimates(
        [HEADERS, source_row(Budget=100, **{"Plan Start": "01/01/2026"})]
    )
    monkeypatch.setattr(
        controls,
        "estimate_project",
        lambda *a, **k: {
            "available": True,
            "complete": False,
            "missing_hours": 120,
            "hours": 120,
            "cost": None,
            "entries": [
                {
                    "entry_id": "one",
                    "hours": 120,
                    "cost": None,
                    "reason": "annual_rate_pending",
                }
            ],
        },
    )
    controls.prepare()
    result = controls.report(AccessScope.everything())
    assert result["totals"]["overrun"] == 20
    assert result["issues"][0]["code"] == "hours_overrun"
    pending = next(i for i in result["issues"] if i["code"] == "rates_partial")
    assert pending["source"] == "Master rates" and pending["owner"] == "Flor"
    assert result["totals"]["cost"] is None


def test_mixed_source_generation_is_not_published(source, monkeypatch):
    identity = controls.identity
    calls = 0

    def changing():
        nonlocal calls
        calls += 1
        signature, inputs = identity()
        return (signature if calls == 1 else "changed", inputs)

    monkeypatch.setattr(controls, "identity", changing)
    with pytest.raises(ValueError, match="fuentes cambiaron"):
        controls.prepare()
    assert not ControlSnapshot.objects.exists()


def test_scope_is_filtered_before_entry_conflict_and_no_ledger_is_exposed(
    client, enforced
):
    first = row()
    foreign = row("OTHER.001", "Other")
    foreign["ledger"][0]["cost"] = 99000
    signature, inputs = controls.identity()
    ControlSnapshot.objects.create(
        signature=signature, inputs=inputs, rows=[first, foreign]
    )
    enforced(
        "reader",
        caps={"view_costs"},
        scope=AccessScope.limited(accounts=["Aramark"]),
    )
    response = client.get(URL).json()["data"]
    assert response["totals"]["cost"] == 1200
    assert response["totals"]["entry_conflicts"] == 0
    assert len(response["rows"]) == 1
    assert "Other" not in str(response) and "entry-1" not in str(response)
    assert client.get(URL, {"nombre": "Other"}).status_code == 403
    assert (
        client.get(URL, {"nombre": "Aramark", "id": "AMK.015_S1"}).json()[
            "data"
        ]["rows"]
        == []
    )


def test_api_requires_cost_permission(client, enforced):
    enforced("restricted")
    assert client.get(URL).status_code == 403


def test_stale_read_does_not_publish_prior_values(monkeypatch):
    signature, inputs = controls.identity()
    ControlSnapshot.objects.create(
        signature=signature, inputs=inputs, rows=[row()]
    )
    values = iter([(signature, deepcopy(inputs)), ("changed", inputs)])
    monkeypatch.setattr(controls, "identity", lambda: next(values))
    result = controls.report(AccessScope.everything())
    assert not result["available"] and result["rows"] == []

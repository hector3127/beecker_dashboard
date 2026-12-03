"""Project costs retain block selection and historical financial rates."""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from apps.portal.services import operational_results as store
from apps.portal.services import project_clockify_results as sections
from apps.portal.services import project_consumed_cost as costs
from apps.portal.services.revenue_costs import prepare_cost_context
from core.data_cache import bump_revision, read_revision
from core.time_entries.models import TimeEntry
from tests.portal.test_financial_reconciliation_rates import repository

pytestmark = pytest.mark.django_db
CUT = datetime.fromisoformat("2026-03-20T23:00:00-06:00")


def entry(key="one", day="2026-01-02", hours=1, name="Ana", **kwargs):
    return TimeEntry(
        key,
        "clockify-project",
        name,
        datetime.fromisoformat(day + "T12:00:00-06:00") if day else None,
        hours,
        kwargs.pop("billable", True),
        999,
        **kwargs,
    )


def context(crossmargin=None):
    return prepare_cost_context(
        reader=repository([], crossmargin=crossmargin), ids=[]
    )


def test_monthly_band_previous_band_and_unique_entries_include_nonbillable():
    january = entry(hours=2)
    result = costs.price_entries(
        [
            january,
            january,
            entry("feb", "2026-02-02", 3, billable=False),
            entry("march", "2026-03-02", 4),
        ],
        context(),
        CUT,
    )
    assert result["cost"] == 130
    assert result["hours"] == 9
    assert result["entryCount"] == 3
    assert result["complete"]
    assert result["rateSources"] == ["Bandas/rol"]


def test_crossmargin_uses_same_priority_as_finance():
    pricing = context([["Nombre", 1, 2, 3], ["Ana", 7, 8, 9]])
    result = costs.price_entries(
        [entry(hours=2), entry("march", "2026-03-02", 4)], pricing, CUT
    )
    assert result["cost"] == 50
    assert result["rateSources"] == ["CrossMargen"]


def test_missing_rate_or_date_keeps_known_cost_partial():
    result = costs.price_entries(
        [
            entry(hours=2),
            entry("unknown", name="Sin banda", hours=3),
            entry("no-date", day=None, hours=4),
        ],
        context(),
        CUT,
    )
    assert result["cost"] == 20
    assert result["missingHours"] == 7
    assert not result["complete"]


def test_all_missing_rates_remain_unavailable_and_known_empty_is_zero():
    assert (
        costs.price_entries([entry(name="Sin banda")], context(), CUT)["cost"]
        is None
    )
    empty = costs.price_entries([], context(), CUT)
    assert empty["cost"] == 0 and empty["complete"]


def test_cutoff_clips_crossing_entry_and_excludes_later_records():
    result = costs.price_entries(
        [
            entry(
                "crossing",
                "2026-03-20",
                3,
                started_at=datetime.fromisoformat("2026-03-20T22:00:00-06:00"),
            ),
            entry("later", "2026-03-21", 8),
        ],
        context(),
        CUT,
    )
    assert result["cost"] == 20
    assert result["hours"] == 1


def test_calculation_preserves_the_selected_sprint(monkeypatch, settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = CUT.isoformat()
    monkeypatch.setattr(costs.timezone, "localdate", lambda: CUT.date())
    monkeypatch.setattr(costs.timezone, "now", lambda: CUT)
    reader = repository([])
    monkeypatch.setattr(store, "reader", lambda: reader)
    monkeypatch.setattr(store, "loader", lambda **kw: Mock())
    monkeypatch.setattr(
        costs.project_rpc,
        "hours_loader",
        lambda *a, **kw: (
            lambda pid: SimpleNamespace(
                entries=[
                    entry(task_name="Discovery_S1"),
                    entry("s2", task_name="Discovery_S2", hours=10),
                ]
            )
        ),
    )
    monkeypatch.setattr(
        costs.project_rpc,
        "build_sources",
        lambda _: SimpleNamespace(
            project_rows=[{"ID_Proyecto": "AMK.001_S1", "Servicio": "RaaS"}]
        ),
    )
    assert costs.calculate("AMK.001_S1")["cost"] == 10


def test_published_project_cost_avoids_recalculation_and_invalidates(
    monkeypatch, settings, client
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    result = costs.price_entries([entry()], context(), CUT)
    with store.preparation_scope() as state:
        store.stage("project_cost", {"project_id": "AMK.001_S1"}, result)
        store.publish(state, read_revision())
    calculate = Mock(side_effect=AssertionError("Rebuild"))
    monkeypatch.setattr(sections, "calculate", calculate)
    response = client.get(
        "/api/v1/screens/proyectos/AMK.001_S1/costo-consumido/"
    )
    assert response.status_code == 200
    assert response.json()["data"] == {
        key: value for key, value in result.items() if key != "breakdown"
    }
    detail = client.get(
        "/api/v1/screens/proyectos/AMK.001_S1/costo-consumido/detalle/"
    )
    assert detail.status_code == 200
    assert detail.json()["data"] == result
    calculate.assert_not_called()
    bump_revision()
    calculate.side_effect = None
    calculate.return_value = ({"ok": False, "error": "Current"}, False)
    assert sections.read("cost", "AMK.001_S1")["error"] == "Current"


def test_cost_requires_financial_permission_before_reading_sources(
    enforced, client, monkeypatch
):
    from apps.portal.api.project_detail import ProjectConsumedCostView

    load = Mock(side_effect=AssertionError("Private cost"))
    monkeypatch.setattr(ProjectConsumedCostView, "load", load)
    enforced("operations-only")
    assert (
        client.get(
            "/api/v1/screens/proyectos/AMK.001_S1/costo-consumido/"
        ).status_code
        == 403
    )
    load.assert_not_called()

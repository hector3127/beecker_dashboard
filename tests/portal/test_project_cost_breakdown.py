"""Cost detail traces the unchanged scoped cost calculation."""

from datetime import datetime
from unittest.mock import Mock

import pytest

from apps.portal.services import project_consumed_cost as costs
from tests.portal.test_project_consumed_cost import CUT, context, entry

pytestmark = pytest.mark.django_db


def test_breakdown_reconciles_billable_nonbillable_and_historical_rates():
    same = entry("a", hours=2)
    result = costs.price_entries(
        [
            same,
            same,
            entry("b", hours=3, billable=False),
            entry("c", "2026-03-02", 4),
        ],
        context(),
        CUT,
    )
    rows = result["breakdown"]["rows"]
    assert result["cost"] == 130
    assert len(rows) == 2
    assert sum(row["cost"] for row in rows) == result["cost"]
    assert sum(row["hours"] for row in rows) == result["hours"]
    assert sum(row["billableHours"] for row in rows) == 6
    assert sum(row["nonBillableHours"] for row in rows) == 3
    assert sum(len(row["entries"]) for row in rows) == result["entryCount"]
    jan = rows[0]
    assert jan["month"] == "2026-01" and jan["rate"] == 10
    assert jan["rateSource"] == "Bandas/rol" and jan["band"]
    assert jan["entries"][1]["billable"] is False
    assert jan["entries"][1]["cost"] == 30
    assert rows[1]["rate"] == 20


def test_missing_evidence_is_not_zero_and_records_keep_reason():
    result = costs.price_entries(
        [
            entry(hours=1),
            entry("unknown", name="Sin banda", hours=2),
            entry("no-day", day=None, hours=3),
            entry("", hours=4),
        ],
        context(),
        CUT,
    )
    rows = result["breakdown"]["rows"]
    assert result["cost"] == 10 and result["missingHours"] == 9
    assert not result["complete"]
    assert {row["missingReason"] for row in rows if row["missingReason"]} == {
        "Sin banda o tarifa de costo",
        "Sin fecha",
        "Sin ID de registro",
    }
    for row in rows:
        if row["missingReason"]:
            assert row["cost"] is None
            assert all(e["cost"] is None for e in row["entries"])


def test_detail_records_use_clipped_duration_and_crossmargin_source():
    result = costs.price_entries(
        [
            entry(
                "crossing",
                "2026-03-20",
                3,
                billable=False,
                started_at=datetime.fromisoformat("2026-03-20T22:00:00-06:00"),
            ),
            entry("later", "2026-03-21", 10),
        ],
        context([["Nombre", 1, 2, 3], ["Ana", 7, 8, 9]]),
        CUT,
    )
    (row,) = result["breakdown"]["rows"]
    assert row["rateSource"] == "CrossMargen" and row["rate"] == 9
    assert row["nonBillableHours"] == 1 and row["hours"] == 1
    assert row["cost"] == result["cost"] == 9
    assert row["entries"][0]["hours"] == 1
    assert row["entries"][0]["registeredHours"] == 3
    assert len(row["entries"]) == 1


def test_cost_detail_rejects_operations_only_access_before_loading(
    enforced,
    client,
    monkeypatch,
):
    from apps.portal.api.project_detail import ProjectConsumedCostDetailView

    load = Mock(side_effect=AssertionError("Private financial records"))
    monkeypatch.setattr(ProjectConsumedCostDetailView, "load", load)
    enforced("operations-only")
    assert (
        client.get(
            "/api/v1/screens/proyectos/AMK.001_S1/costo-consumido/detalle/"
        ).status_code
        == 403
    )
    load.assert_not_called()

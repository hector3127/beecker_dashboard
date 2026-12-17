"""Malformed provider totals cannot abort prefetch or prove zero hours."""

from datetime import date
from unittest.mock import Mock

import pytest

from apps.clockify.exceptions import ClockifyRequestError
from apps.clockify.services.clockify_client import ClockifyProject
from apps.portal.services import inventory_hour_batch as service
from tests.portal.test_roc_clockify import raw_entry
from tests.portal.test_sync_optimizations import batch_response, metric

INVALID_TOTALS = [
    None,
    [],
    [None],
    ["invalid"],
    {"entriesCount": 0},
    [{}],
    [{"entriesCount": None}],
    [{"entriesCount": -1}],
    [{"entriesCount": True}],
    [{"entriesCount": "0"}],
]


def batch_client(monkeypatch):
    """Only provider HTTP is replaced; prefetch and fallback remain real."""
    client = Mock()
    monkeypatch.setattr(service, "ClockifyClient", lambda key: client)
    batch = service.InventoryHourBatch(
        [ClockifyProject("p", "AMK.001")],
        "w",
        frozenset(),
        date(2026, 1, 20),
    )
    return batch, client


@pytest.mark.parametrize("totals", INVALID_TOTALS)
def test_incomplete_batch_discards_rows_and_uses_native(monkeypatch, totals):
    batch, client = batch_client(monkeypatch)
    raw = raw_entry("one", "2026-01-02")
    raw["projectId"] = "p"
    response = batch_response([raw])
    response.json.return_value["totals"] = totals
    client.post_workspace_report.return_value = response
    batch.prefetch([[metric("AMK.001")]])
    assert batch.failures == 1
    assert batch.rows == {}
    native = Mock()
    native.fetch_detailed_report_counted.return_value = ([raw], 1)
    first, last = date(2026, 1, 2), date(2026, 1, 5)
    assert batch.fetch("p", date(2026, 1, 1), first, last, native) == (
        [raw],
        1,
    )
    assert native.fetch_detailed_report_counted.call_args.args[:4] == (
        "w",
        "p",
        first,
        last,
    )


@pytest.mark.parametrize("totals", INVALID_TOTALS)
def test_incomplete_zero_summary_never_certifies_zero(monkeypatch, totals):
    batch, client = batch_client(monkeypatch)
    client.post_workspace_report.return_value = batch_response([])
    summary = Mock(status_code=200)
    summary.json.return_value = {"totals": totals}
    client.post_workspace_summary.return_value = summary
    batch.prefetch([[metric("AMK.001")]])
    assert batch.rows == {}
    native = Mock()
    native.fetch_detailed_report_counted.side_effect = ClockifyRequestError(
        "Sin acceso", status_code=403
    )
    with pytest.raises(ClockifyRequestError):
        batch.fetch(
            "p", date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 5), native
        )


def test_bad_later_page_discards_partial_evidence(monkeypatch):
    batch, client = batch_client(monkeypatch)
    payload_builder = service.build_month_payload

    def one_per_page(month, page):
        payload = payload_builder(month, page)
        payload["detailedFilter"]["pageSize"] = 1
        return payload

    monkeypatch.setattr(service, "build_month_payload", one_per_page)
    raw = raw_entry("one", "2026-01-02")
    raw["projectId"] = "p"
    broken = batch_response([])
    broken.json.return_value["totals"] = [None]
    client.post_workspace_report.side_effect = [
        batch_response([raw], expected=2),
        broken,
    ]
    batch.prefetch([[metric("AMK.001")]])
    assert client.post_workspace_report.call_count == 2
    assert batch.rows == {} and batch.failures == 1


def test_failed_batch_does_not_discard_other_months(monkeypatch):
    batch, client = batch_client(monkeypatch)
    batch.cut = date(2026, 2, 20)
    broken = batch_response([])
    broken.json.return_value["totals"] = [None]
    raw = raw_entry("feb", "2026-02-02")
    raw["projectId"] = "p"
    client.post_workspace_report.side_effect = lambda workspace, payload: (
        broken
        if payload["dateRangeStart"].startswith("2026-01")
        else batch_response([raw])
    )
    row = {**metric("AMK.001"), "fechaFin": "2026-02-05"}
    batch.prefetch([[row]])
    assert batch.failures == 1
    assert batch.rows == {("p", date(2026, 2, 1)): [raw]}

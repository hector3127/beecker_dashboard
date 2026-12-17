"""New monthly GSE keeps every local hour and flags personnel exceptions."""

from datetime import date
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.datastore.models import ClockifyMonthSync, SyncRun
from apps.gse.rpc import get_gse_month
from apps.gse.services.catalog import Catalog
from apps.gse.services.workforce_month import read_month
from apps.profitability.models import WorkforceChange
from tests.portal.test_workforce_capacity import employee, entry
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


@pytest.fixture
def ready(source, monkeypatch):
    run = SyncRun.objects.create(kind="test")
    ClockifyMonthSync.objects.create(
        month=date(2026, 12, 1),
        run=run,
        synced_at=timezone.now(),
        entries_count=0,
        total_seconds=0,
    )
    monkeypatch.setattr(
        "apps.gse.services.workforce_month.load_catalog", lambda _: Catalog()
    )
    return source


def test_all_hours_including_unknown_people_and_weekends_are_retained(ready):
    employee(ready)
    entry(3)
    entry(5, uid="unknown", name="Unknown", identity="weekend")
    with patch(
        "apps.gse.rpc.build_context", side_effect=AssertionError("legacy")
    ):
        result = get_gse_month("2026-12")
    assert result["ok"]
    assert sum(a["horas"] for a in result["areas"]) == 2
    assert sum(r["horas"] for r in result["detalle"]) == 2
    assert {a["area"] for a in result["areas"]} == {"Dev", "Por confirmar"}
    assert result["workforce"]["partial"]


def test_transfer_keeps_both_areas_in_detail_without_duplicating_hours(ready):
    p = employee(ready, department="ROC")
    WorkforceChange.objects.create(
        person=p,
        source_sheet="Movimientos",
        source_row=2,
        kind="movement",
        status="effective",
        effective=date(2026, 12, 10),
        previous_department="DEVELOPMENT",
        previous_job="Dev",
        department="ROC",
        job="Monitor",
    )
    entry(3)
    entry(11, identity="after")
    result = read_month(object(), "2026-12")
    assert {r["area"] for r in result["detalle"]} == {"Dev", "ROC"}
    assert sum(r["horas"] for r in result["detalle"]) == 2
    selected = read_month(object(), "2026-12", "ROC")
    assert sum(r["horas"] for r in selected["detalle"]) == 1


def test_hours_after_departure_are_flagged_and_not_erased(ready):
    p = employee(ready)
    p.periods.update(current=False, end=date(2026, 11, 27))
    entry(3)
    result = read_month(object(), "2026-12")
    assert sum(r["horas"] for r in result["detalle"]) == 1
    assert result["areas"][0]["area"] == "Por confirmar"
    assert "vigencia" in result["workforce"]["pending"][0]["motivo"]


def test_missing_sync_does_not_download_or_write(source):
    result = get_gse_month("2026-12", force_refresh=True)
    assert not result["ok"]
    assert "sincronizado" in result["error"]


def test_area_selector_uses_the_same_hr_labels_without_bands():
    from apps.gse.rpc import get_gse_areas

    with (
        patch(
            "apps.portal.services.workforce_capacity.enabled", return_value=True
        ),
        patch(
            "apps.gse.rpc.get_gse_month",
            return_value={
                "ok": True,
                "areas": [{"area": "ROC"}, {"area": "Por confirmar"}],
            },
        ),
        patch(
            "apps.gse.rpc.build_sheet_repository",
            side_effect=AssertionError("legacy"),
        ),
    ):
        result = get_gse_areas()
    assert result["areas"] == ["Por confirmar", "ROC"]

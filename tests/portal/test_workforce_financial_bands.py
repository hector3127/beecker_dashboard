"""Switch band evidence while retaining tariffs, cost formulas and history."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from apps.clockify.services.report_mapper import build_time_entry_from_report
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.financial_results import identity
from apps.portal.services.project_consumed_cost import price_entries
from apps.portal.services.revenue_costs import (
    prepare_cost_context,
    resolve_entry_rate,
)
from apps.profitability.models import (
    AnnualRateSchedule,
    EmploymentPeriod,
    WorkforceChange,
)
from core.time_entries.resource_rates import load_costing_rate_by_resource
from tests.portal.test_financial_reconciliation_rates import repository
from tests.portal.test_project_consumed_cost import entry as cost_entry
from tests.portal.test_workforce_capacity import employee, entry
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


def person(source, band="B2"):
    p = employee(source)
    p.periods.update(band=band, band_since=date(2026, 1, 1))
    entry(3)
    return p


def context(crossmargin=None):
    with applied(ExecutivePeriod(date(2026, 1, 1), date(2026, 12, 31), "anio")):
        return prepare_cost_context(
            reader=repository([], crossmargin=crossmargin), ids=[]
        )


def test_open_month_uses_hr_band_with_original_master_rates(source):
    person(source)
    AnnualRateSchedule.objects.create(
        year=2026,
        revision=1,
        fingerprint="other",
        rates={"b2": {"rate": "999", "source_row": 2}},
        source_rows=[],
        source_synced_at=source.synced_at,
    )
    pricing = context()
    band, origin, rate, rate_source = resolve_entry_rate(
        pricing, "Other name", date(2026, 12, 3), "e1"
    )
    assert band == "B2"
    assert rate == 20
    assert rate_source == "Planilla Máster"
    assert "Vigente:2" in origin
    assert resolve_entry_rate(pricing, "Ana", date(2026, 10, 3))[2:] == (
        30,
        "Bandas/rol",
    )


def test_crossmargin_priority_and_invalid_month_rate_are_unchanged(source):
    person(source)
    assert resolve_entry_rate(
        context([["Nombre", 12], ["Ana", 7]]), "Ana", date(2026, 12, 3), "e1"
    )[2:] == (7, "CrossMargen")
    assert resolve_entry_rate(
        context([["Nombre", 12], ["Ana", 0]]), "Ana", date(2026, 12, 3), "e1"
    )[2:] == (None, "CrossMargen")


def test_previous_positive_band_stays_within_year_and_employment(source):
    p = person(source, "B99")
    p.periods.update(band_since=date(2026, 12, 10))
    WorkforceChange.objects.create(
        person=p,
        source_sheet="Movimientos",
        source_row=3,
        kind="movement",
        status="effective",
        effective=date(2026, 12, 10),
        previous_band="B2",
        band="B99",
    )
    assert (
        resolve_entry_rate(context(), "Ana", date(2026, 12, 15), "e1")[2] == 20
    )
    p.periods.update(start=date(2026, 12, 10))
    EmploymentPeriod.objects.create(
        person=p,
        source_sheet="No vigente",
        source_row=4,
        start=date(2026, 1, 1),
        end=date(2026, 11, 30),
        current=False,
        band="B2",
        band_since=date(2026, 1, 1),
    )
    assert (
        resolve_entry_rate(context(), "Ana", date(2026, 12, 15), "e1")[2]
        is None
    )


def test_missing_source_remains_partial_without_legacy_fallback(source):
    person(source)
    source.rows = []
    source.save(update_fields=["rows"])
    result = price_entries(
        [cost_entry("e1", "2026-12-03", 2)],
        context(),
        datetime(2026, 12, 15, 23, tzinfo=ZoneInfo("America/Mexico_City")),
    )
    assert result["hours"] == 2
    assert result["missingHours"] == 2
    assert not result["complete"]
    assert result["cost"] is None


def test_same_band_preserves_amount_and_records(source, settings):
    person(source)
    reader = repository([])
    reader.read_values("Bandas/rol")[1][-1] = "B2"
    entries = [
        cost_entry("e1", "2026-12-03", 2),
        cost_entry("e2", "2026-10-03", 3, billable=False),
    ]
    cut = datetime(2026, 12, 15, 23, tzinfo=ZoneInfo("America/Mexico_City"))
    with applied(ExecutivePeriod(date(2026, 1, 1), date(2026, 12, 31), "anio")):
        hr_context = prepare_cost_context(reader=reader, ids=[])
        settings.PLANILLA_MASTER_SPREADSHEET_ID = ""
        old_context = prepare_cost_context(reader=reader, ids=[])
        old = price_entries(entries, old_context, cut)
        settings.PLANILLA_MASTER_SPREADSHEET_ID = "capacity-hr"
        new = price_entries(entries, hr_context, cut)
    assert new["cost"] == old["cost"] == 130
    assert new["hours"] == old["hours"] == 5
    assert new["entryCount"] == old["entryCount"] == 2


def test_hr_update_changes_open_financial_signature_only(source):
    with applied(ExecutivePeriod(date(2026, 11, 1), date(2026, 11, 30), "mes")):
        historical = identity()
    with applied(ExecutivePeriod(date(2026, 12, 1), date(2026, 12, 31), "mes")):
        current = identity()
    source.revision += 1
    source.save(update_fields=["revision"])
    with applied(ExecutivePeriod(date(2026, 11, 1), date(2026, 11, 30), "mes")):
        assert identity() == historical
    with applied(ExecutivePeriod(date(2026, 12, 1), date(2026, 12, 31), "mes")):
        assert identity() != current


def test_clockify_mapper_retains_old_month_rate_and_uses_hr_for_new(source):
    person(source)
    reader = repository([])
    reader.read_values = (
        lambda original: (
            lambda name: (
                [["Nombre", "Banda"], ["Ana", "B1"]]
                if name == "Banda salarial"
                else original(name)
            )
        )
    )(reader.read_values)
    reader.sheet_exists = (
        lambda original: lambda name: name == "Banda salarial" or original(name)
    )(reader.sheet_exists)
    rates = load_costing_rate_by_resource(reader)
    raw = {
        "id": "e1",
        "userId": "u1",
        "userName": "Ana",
        "timeInterval": {"start": "2026-12-03T12:00:00Z", "duration": 3600},
        "billable": True,
    }
    current = build_time_entry_from_report(
        raw, "P.001", rates, ZoneInfo("America/Mexico_City")
    )
    raw["timeInterval"]["start"] = "2026-11-03T12:00:00Z"
    historical = build_time_entry_from_report(
        raw, "P.001", rates, ZoneInfo("America/Mexico_City")
    )
    assert current.costing_rate == 20
    assert historical.costing_rate == 10
    assert current.duration_hours == historical.duration_hours == 1

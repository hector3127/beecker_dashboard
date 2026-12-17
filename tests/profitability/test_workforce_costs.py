"""Time-specific standard estimates stay separate from financial actuals."""

from copy import deepcopy
from datetime import date

import pytest
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import ClockifyTimeEntry, Person, SheetSnapshot
from apps.profitability.models import AnnualRateSchedule, SourceSnapshot
from apps.profitability.workforce import HEADERS, save_workforce, source_name
from apps.profitability.workforce_costs import estimate_project
from apps.profitability.workforce_rates import WorkforceRates, import_rates
from core.data_cache import read_revision
from core.exceptions import DashboardError

pytestmark = pytest.mark.django_db
URL = "/api/v1/profitability/project-workforce/"


@pytest.fixture
def hr(settings):
    settings.PLANILLA_MASTER_SPREADSHEET_ID = "hr"
    Person.objects.create(
        name="Ana Perez", key="ana perez", clockify_user_id="user-1"
    )
    sheets = {name: [headers] for name, headers in HEADERS.items()}
    sheets["Vigente"].append(
        ["Ana Perez", "Delivery", "Dev", "B1", "2025-01-01", "2024-01-01"]
    )
    save_workforce("hr", sheets)
    SheetSnapshot.objects.create(
        name="Master rates",
        synced_at=timezone.now(),
        rows=[["Banda", "Costing Rate"], ["B1", 10.5], ["B2", 20], ["A3", 8]],
    )
    import_rates(2026)
    return sheets


def entry(
    day="2026-01-10", seconds=3600, identity="entry-1", user="user-1", start=""
):
    return ClockifyTimeEntry.objects.create(
        entry_id=identity,
        project_id="clock-project",
        user_id=user,
        user_name="Ana Perez",
        entry_date=date.fromisoformat(day),
        month=date.fromisoformat(day).replace(day=1),
        duration_seconds=seconds,
        start=start,
    )


def selection(*rows):
    return {
        "complete": True,
        "hours": sum(row.duration_seconds / 3600 for row in rows),
        "entry_metadata_version": 2,
        "entry_details": {
            row.entry_id: {
                "person": row.user_name,
                "hours": row.duration_seconds / 3600,
                "rate": 9999,
            }
            for row in rows
        },
        "entries": {row.entry_id: 9999 for row in rows},
    }


def estimate(saved):
    return estimate_project(saved, date(2026, 1, 1), date(2026, 12, 31))


def test_known_cost_uses_hr_rate_and_never_mutates_financial_evidence(hr):
    saved = selection(entry(seconds=5400))
    original = deepcopy(saved)
    revision = read_revision()
    result = estimate(saved)
    assert result["cost"] == 15.75
    assert result["hours"] == 1.5
    assert result["complete"] and result["deduplicated_entries"] == 1
    assert result["entries"][0]["source_sheet"] == "Vigente"
    assert result["entries"][0]["rate_revision"] == 1
    assert saved == original and read_revision() == revision


def test_band_change_midmonth_splits_the_same_employee(hr):
    hr["Vigente"][1][3:5] = ["B2", "2026-01-15"]
    hr["Aumentos de banda"] += [
        ["Ana Perez", "B1", "2025-01-01"],
        ["Ana Perez", "B2", "2026-01-15"],
    ]
    save_workforce("hr", hr)
    result = estimate(
        selection(entry("2026-01-14"), entry("2026-01-15", identity="entry-2"))
    )
    assert result["cost"] == 30.5
    assert {p["band"] for p in result["people"]} == {"B1", "B2"}
    assert result["complete"]


@pytest.mark.parametrize("state", ["En pausa", "Cancelado", "En proceso"])
def test_unexecuted_raise_does_not_change_the_rate(hr, state):
    hr["Aumentos de banda"].append(["Ana Perez", "B2", state])
    save_workforce("hr", hr)
    assert estimate(selection(entry()))["cost"] == 10.5


def test_current_band_is_not_used_before_its_documented_start(hr):
    hr["Vigente"][1][4] = "2026-06-01"
    save_workforce("hr", hr)
    result = estimate(selection(entry()))
    assert result["cost"] is None and not result["complete"]
    assert result["missing_hours"] == 1
    assert result["entries"][0]["reason"] == "historical_band_pending"


def test_later_movement_cannot_bridge_an_undocumented_earlier_raise(hr):
    hr["Vigente"][1][3:5] = ["B2", "2026-06-01"]
    hr["Movimientos"].append(
        [
            "Ana Perez",
            "Delivery",
            "Dev",
            "B2",
            "",
            "Operaciones",
            "Delivery",
            "Dev",
            "",
            "B2",
            "2026-11-01",
        ]
    )
    save_workforce("hr", hr)
    assert (
        WorkforceRates().resolve("user-1", date(2026, 1, 1))["reason"]
        == "historical_band_pending"
    )


def test_previous_band_from_a_movement_can_document_the_prior_interval(hr):
    hr["Vigente"][1][3:5] = ["B2", "2026-06-01"]
    hr["Movimientos"].append(
        [
            "Ana Perez",
            "Delivery",
            "Dev",
            "B1",
            "",
            "Operaciones",
            "Delivery",
            "Dev",
            "",
            "B2",
            "2026-06-01",
        ]
    )
    save_workforce("hr", hr)
    resolved = WorkforceRates().resolve("user-1", date(2026, 1, 1))
    assert resolved["band"] == "B1" and not resolved["reason"]
    assert resolved["source_sheet"] == "Movimientos"


def test_rehire_does_not_fill_a_gap_with_the_previous_employment(hr):
    hr["Vigente"][1][4:6] = ["2026-06-01", "2026-06-01"]
    hr["No vigente"].append(["Ana Perez", "2024-01-01", "2025-12-31"])
    save_workforce("hr", hr)
    assert (
        WorkforceRates().resolve("user-1", date(2026, 1, 1))["reason"]
        == "employment_period_pending"
    )


def test_conflicting_bands_remain_pending(hr):
    hr["Aumentos de banda"].append(["Ana Perez", "B2", "2026-01-01"])
    save_workforce("hr", hr)
    assert estimate(selection(entry()))["cost"] is None


def test_missing_annual_band_never_becomes_zero(hr):
    hr["Vigente"][1][3] = "C1,5"
    save_workforce("hr", hr)
    result = estimate(selection(entry()))
    assert result["cost"] is None and not result["complete"]
    assert result["entries"][0]["reason"] == "annual_rate_pending"


def test_annual_rates_retain_prior_year_and_revisions(hr):
    assert import_rates(2026).revision == 1
    source = SheetSnapshot.objects.get(name="Master rates")
    source.rows[1][1] = 30
    source.save()
    import_rates(2027)
    resolver = WorkforceRates()
    assert resolver.resolve("user-1", date(2026, 1, 1))["rate"] == "10.5"
    assert resolver.resolve("user-1", date(2027, 1, 1))["rate"] == "30"
    import_rates(2026)
    assert AnnualRateSchedule.objects.filter(year=2026).count() == 2
    assert (
        AnnualRateSchedule.objects.get(year=2026, revision=1).rates["b1"][
            "rate"
        ]
        == "10.5"
    )


def test_no_rate_is_borrowed_from_another_year(hr):
    assert (
        WorkforceRates().resolve("user-1", date(2027, 1, 1))["reason"]
        == "annual_rate_pending"
    )


def test_bad_rate_import_keeps_previous_schedule(hr):
    source = SheetSnapshot.objects.get(name="Master rates")
    source.rows[1][1] = "#REF!"
    source.save()
    with pytest.raises(DashboardError):
        import_rates(2026)
    assert AnnualRateSchedule.objects.count() == 1


def test_hours_without_local_identity_or_allocation_stay_pending(hr):
    saved = selection(entry())
    ClockifyTimeEntry.objects.all().delete()
    result = estimate(saved)
    assert result["cost"] is None and result["missing_hours"] == 1
    saved["entry_details"] = {}
    result = estimate(saved)
    assert result["cost"] is None and not result["complete"]


def test_partial_allocation_and_stale_hr_never_claim_completeness(hr):
    saved = selection(entry())
    saved["allocation_pending_entries"] = 1
    result = estimate(saved)
    assert result["cost"] == 10.5 and not result["complete"]
    saved.pop("allocation_pending_entries")
    SourceSnapshot.objects.filter(pk=source_name("hr")).update(
        error="Error de lectura"
    )
    assert not estimate(saved)["complete"]


def test_confirmed_empty_selection_is_zero_and_absent_selection_is_unknown(hr):
    assert estimate(selection())["cost"] == 0
    assert estimate(None)["cost"] is None


def test_unpublished_selection_never_writes_financial_results(
    hr, settings, monkeypatch
):
    from unittest.mock import Mock

    from apps.portal.models import FinancialPreparation
    from apps.portal.services import (
        financial_results,
        financial_sources,
        revenue_costs,
    )
    from apps.profitability.workforce_costs import project_evidence

    settings.FINANCIAL_PREPARED_ENABLED = True
    selected = selection(entry())
    monkeypatch.setattr(
        revenue_costs, "account_project_cost", lambda *args: None
    )
    monkeypatch.setattr(financial_sources, "financial_reader", lambda: object())
    monkeypatch.setattr(revenue_costs, "project_ids", lambda reader: ["P"])

    def select(pid, context):
        assert context.rates == context.bands == context.crossmargin == {}
        financial_results.draft().costs[pid.casefold()] = selected

    monkeypatch.setattr(revenue_costs, "calculate_project_cost", select)
    publish = Mock(side_effect=AssertionError("A read cannot publish finance"))
    monkeypatch.setattr(financial_results, "publish", publish)
    revision = read_revision()
    result, error = project_evidence("P", "Acme")
    assert result == selected and not error
    assert financial_results.draft() is None
    assert not FinancialPreparation.objects.exists()
    assert read_revision() == revision
    publish.assert_not_called()


def test_explicit_cutoff_clips_hours_and_excludes_later_days(hr, settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-01-10T23:00:00-06:00"
    first = entry(seconds=7200, start="2026-01-10T22:00:00-06:00")
    later = entry("2026-01-11", identity="entry-2")
    result = estimate(selection(first, later))
    assert result["hours"] == 1 and result["cost"] == 10.5


@pytest.fixture
def cost_api(hr, monkeypatch):
    from apps.portal.services import financial_sources, revenue_costs

    saved = selection(entry())
    monkeypatch.setattr(financial_sources, "financial_reader", lambda: object())
    monkeypatch.setattr(
        revenue_costs,
        "project_ids",
        lambda reader, account: ["AMK.004_CR"] if account == "Acme" else [],
    )
    monkeypatch.setattr(
        revenue_costs, "account_project_cost", lambda pid, account: saved
    )
    return {
        "nombre": "Acme",
        "id": "AMK.004_CR",
        "periodo": "anio",
        "anio": 2026,
    }


def test_estimate_api_restricts_account_and_project(client, cost_api, enforced):
    enforced(
        "allowed",
        caps={"view_costs"},
        scope=AccessScope.limited(accounts=["Acme"]),
    )
    response = client.get(URL, cost_api)
    assert (
        response.status_code == 200 and response.json()["data"]["cost"] == 10.5
    )
    assert client.get(URL, {**cost_api, "nombre": "Other"}).status_code == 403
    assert client.get(URL, {**cost_api, "id": "Other"}).status_code == 404
    assert client.get(URL, {**cost_api, "anio": 2025}).status_code == 400


def test_estimate_api_requires_cost_permission(client, cost_api, enforced):
    enforced("restricted")
    assert client.get(URL, cost_api).status_code == 403


def test_estimate_supports_exact_owned_source_without_financial_row(
    client, cost_api, monkeypatch
):
    from apps.portal.services import revenue_costs
    from apps.profitability.operational_estimates import import_estimates
    from apps.profitability.sources import unavailable
    from tests.profitability.test_operational_estimates import (
        HEADERS,
        source_row,
    )

    monkeypatch.setattr(revenue_costs, "project_ids", lambda *args: [])
    import_estimates([HEADERS, source_row("AMK.004_CR", Client="Acme")])
    assert client.get(URL, cost_api).status_code == 200
    assert client.get(URL, {**cost_api, "id": "AMK.004"}).status_code == 404
    unavailable("Estimacion_operativa", "Origen pendiente")
    assert client.get(URL, cost_api).status_code == 404


def test_estimate_api_rejects_mixed_hr_revisions(client, cost_api, monkeypatch):
    from apps.profitability import workforce_costs

    calculate = workforce_costs.estimate_project

    def changed(*args):
        result = calculate(*args)
        SourceSnapshot.objects.filter(pk=source_name("hr")).update(revision=2)
        return result

    monkeypatch.setattr(workforce_costs, "estimate_project", changed)
    result = client.get(URL, cost_api).json()["data"]
    assert not result["available"] and result["cost"] is None
    assert result["people"] == result["entries"] == []


def test_estimate_rejects_changed_own_project_membership(
    client, cost_api, monkeypatch
):
    from apps.portal.services import revenue_costs
    from apps.profitability import workforce_costs
    from apps.profitability.operational_estimates import NAME, import_estimates
    from tests.profitability.test_operational_estimates import (
        HEADERS,
        source_row,
    )

    monkeypatch.setattr(revenue_costs, "project_ids", lambda *args: [])
    import_estimates([HEADERS, source_row("AMK.004_CR", Client="Acme")])
    calculate = workforce_costs.estimate_project

    def changed(*args):
        result = calculate(*args)
        SourceSnapshot.objects.filter(pk=NAME).update(revision=2)
        return result

    monkeypatch.setattr(workforce_costs, "estimate_project", changed)
    data = client.get(URL, cost_api).json()["data"]
    assert not data["available"] and data["cost"] is None
    assert data["people"] == data["entries"] == []

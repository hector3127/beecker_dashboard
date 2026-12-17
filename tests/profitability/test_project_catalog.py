"""2026 navigation uses dated evidence without changing financial sources."""

from datetime import date

import pytest
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import (
    Client,
    ClockifyTimeEntry,
    Project,
    SheetSnapshot,
)
from apps.profitability import project_catalog
from core.data_cache import read_revision

pytestmark = pytest.mark.django_db


@pytest.fixture
def sources(monkeypatch):
    monkeypatch.setattr(project_catalog, "azure_scopes", lambda: [])
    client = Client.objects.create(key="acme", name="Acme")
    for pid in (
        "OLD.001",
        "LIVE.001",
        "OPEN.001",
        "HOURS.001",
        "HOURS.001_S2",
        "NEW.001",
    ):
        Project.objects.create(internal_id=pid, base_id=pid, client=client)
    SheetSnapshot.objects.create(
        name="MPB",
        synced_at=timezone.now(),
        rows=[
            ["ID", "CLIENTE", "INICIO", "FIN"],
            ["OLD.001", "Acme", "01/01/2024", "31/12/2025"],
            ["LIVE.001", "Acme", "01/01/2025", "01/02/2026"],
            ["OPEN.001", "Acme", "01/01/2025", ""],
            ["HOURS.001", "Acme", "01/01/2024", "31/12/2025"],
            ["NEW.001", "Acme", "01/01/2027", "01/02/2027"],
        ],
    )
    return AccessScope.limited(accounts=["Acme"])


def clockify(pid="HOURS.001", day=date(2026, 1, 1)):
    return ClockifyTimeEntry.objects.create(
        entry_id="e1",
        project_id="clock-id",
        project_name=pid + " Proyecto",
        user_id="u1",
        user_name="Persona",
        entry_date=day,
        month=day.replace(day=1),
        duration_seconds=3600,
    )


def test_old_start_is_allowed_when_execution_overlaps_2026(sources):
    before = read_revision()
    data = project_catalog.catalog(sources)
    account = data["accounts"][0]
    assert {p["id"] for p in account["projects"]} == {"LIVE.001", "NEW.001"}
    assert {p["id"] for p in account["pending_projects"]} == {
        "OPEN.001",
        "HOURS.001_S2",
    }
    assert account["active"]
    assert read_revision() == before
    assert Project.objects.count() == 6


def test_2026_hours_override_old_dates_without_inheriting_child_scope(sources):
    original = clockify()
    data = project_catalog.catalog(sources)["accounts"][0]
    live = {p["id"]: p for p in data["projects"]}
    assert live["HOURS.001"]["evidence"] == ["Clockify"]
    assert "HOURS.001_S2" not in live
    original.refresh_from_db()
    assert original.duration_seconds == 3600


def test_2025_hours_do_not_make_a_project_current(sources):
    clockify(day=date(2025, 12, 31))
    assert "HOURS.001" not in {
        p["id"]
        for p in project_catalog.catalog(sources)["accounts"][0]["projects"]
    }


def test_revenue_without_project_id_keeps_account_visible(sources):
    SheetSnapshot.objects.create(
        name="DataRevenue",
        synced_at=timezone.now(),
        rows=[
            ["Status"],
            ["collected", "Account only", "", "", "", "", "2026-01-01", 100],
        ],
    )
    scope = AccessScope.limited(accounts=["Account only"])
    account = project_catalog.catalog(scope)["accounts"][0]
    assert account["active"] and not account["projects"]


def test_shared_clockify_project_cannot_prove_a_scoped_accounts_activity(
    sources,
):
    other = Client.objects.create(key="other", name="Other")
    Project.objects.create(
        internal_id="OTHER.001", base_id="OTHER.001", client=other
    )
    SheetSnapshot.objects.create(
        name="DataRevenue",
        synced_at=timezone.now(),
        rows=[
            ["Status"],
            ["collected", "Other", "", "", "HOURS.001", "", "2025-01-01", 100],
        ],
    )
    clockify()
    data = project_catalog.catalog(sources)
    assert [a["name"] for a in data["accounts"]] == ["Acme"]
    assert "HOURS.001" not in {p["id"] for p in data["accounts"][0]["projects"]}


def test_bad_dates_are_pending_instead_of_confirmed_activity(sources):
    snapshot = SheetSnapshot.objects.get(name="MPB")
    snapshot.rows.append(["BAD.001", "Acme", "2027-01-01", "2024-01-01"])
    snapshot.save()
    account = project_catalog.catalog(sources)["accounts"][0]
    assert "BAD.001" in {p["id"] for p in account["pending_projects"]}


def test_inaccessible_accounts_are_not_returned(sources):
    assert (
        project_catalog.catalog(AccessScope.limited(accounts=["Nobody"]))[
            "accounts"
        ]
        == []
    )


def test_compound_revenue_ids_do_not_create_a_guessed_project(sources):
    SheetSnapshot.objects.create(
        name="DataRevenue",
        synced_at=timezone.now(),
        rows=[
            ["Status"],
            [
                "collected",
                "Acme",
                "",
                "",
                "ONE.001, TWO.002",
                "",
                "2026-01-01",
                100,
            ],
        ],
    )
    account = project_catalog.catalog(sources)["accounts"][0]
    assert not any(
        p["id"] == "ONE.001, TWO.002"
        for p in account["projects"] + account["pending_projects"]
    )

"""La matriz y su desglose usan los mismos registros Billable al corte."""

from datetime import date
from types import SimpleNamespace

import pytest
from django.utils import timezone

from apps.datastore.models import ClockifyMonthSync, ClockifyTimeEntry, SyncRun
from apps.portal.services.clockify_capacity import FOOD_PROJECT_ID
from apps.portal.services.resource_billable_hours import monthly_rows, records

pytestmark = pytest.mark.django_db
URL = "/api/v1/screens/facturabilidad/recurso/registros/"


@pytest.fixture
def hours(settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-23T23:00:00-06:00"
    run = SyncRun.objects.create(kind="test")
    ClockifyMonthSync.objects.create(
        month=date(2026, 11, 1),
        entries_count=5,
        total_seconds=18000,
        synced_at=timezone.now(),
        run=run,
    )
    for i, (name, project, billable, start) in enumerate(
        [
            ("Ana", "p", True, "2026-11-20T09:00:00-06:00"),
            ("Ana", "p", False, "2026-11-20T10:00:00-06:00"),
            ("Ana", FOOD_PROJECT_ID, True, "2026-11-20T11:00:00-06:00"),
            ("Ana", "p", True, "2026-11-23T22:30:00-06:00"),
            ("Eva", "p", True, "2026-11-20T11:00:00-06:00"),
            ("Ana", "p", True, "2026-11-24T11:00:00-06:00"),
        ]
    ):
        ClockifyTimeEntry.objects.create(
            entry_id=str(i),
            month=date(2026, 11, 1),
            entry_date=date.fromisoformat(start[:10]),
            user_name=name,
            user_id=name,
            project_id=project,
            project_name="Proyecto",
            billable=billable,
            start=start,
            duration_seconds=3600,
            description="Validación <script>",
            task_name="Tarea",
            tags=["Cliente"],
        )


def test_registered_hours_and_detail_agree_without_food_or_future(hours):
    people = [SimpleNamespace(name="Ana", role="Dev", inactive=False)]
    matrix = monthly_rows(people, ["2026-10", "2026-11"])
    assert matrix[0]["months"] == [
        {"month": "2026-10", "hours": None},
        {"month": "2026-11", "hours": 1.5},
    ]
    rows = records("2026-11", "ANA")
    assert len(rows) == 2
    assert sum(r["hours"] for r in rows) == 1.5
    assert rows[0]["task"] == "Tarea"
    assert records("2026-11", "Sin horas") == []
    assert records("2026-10", "Ana") is None


def test_detail_api_validates_and_distinguishes_missing_source(client, hours):
    body = client.get(URL, {"mes": "2026-11", "persona": "Ana"}).json()["data"]
    assert body["total"] == 1.5 and len(body["rows"]) == 2
    missing = client.get(URL, {"mes": "2026-10", "persona": "Ana"}).json()[
        "data"
    ]
    assert missing["available"] is False and missing["total"] is None
    for params in (
        {"mes": "2026-11"},
        {"mes": "invalid", "persona": "Ana"},
        {"mes": "0000-11", "persona": "Ana"},
    ):
        assert client.get(URL, params).status_code == 400


def test_detail_requires_whole_portfolio_access(client, enforced, hours):
    from apps.access.scope import AccessScope

    enforced("limited", scope=AccessScope.limited(accounts=["ACME"]))
    assert (
        client.get(URL, {"mes": "2026-11", "persona": "Ana"}).status_code == 403
    )


def test_complete_detail_keeps_nonbillable_and_daily_totals(
    client, hours, monkeypatch
):
    monkeypatch.setattr(
        "apps.portal.services.resource_hours_detail.build_team_capacity",
        lambda *args: {"filas": []},
    )
    body = client.get(
        URL, {"mes": "2026-11", "persona": "Ana", "completo": "1"}
    ).json()["data"]
    assert body["total"] == 2.5
    assert body["billable"] == 1.5
    assert body["nonbillable"] == 1
    assert len(body["rows"]) == 3
    assert len(body["matrix"]) == 2
    assert sum(sum(row["daily"].values()) for row in body["matrix"]) == 2.5
    assert len(body["days"]) == 30
    assert {row["facturable"] for row in body["matrix"]} == {
        "Facturable",
        "No facturable",
    }

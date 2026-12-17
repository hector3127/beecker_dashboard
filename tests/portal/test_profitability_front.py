"""New shells and read adapter preserve source figures and access scope."""

import pytest
from django.utils import timezone

from apps.access.scope import AccessScope
from apps.datastore.models import SheetSnapshot
from apps.portal.api import profitability as api

pytestmark = pytest.mark.django_db
URL = "/api/v1/profitability/portfolio/"


def test_profitability_rejects_pre_2026_period_without_affecting_other_views(
    client,
):
    response = client.get(URL, {"periodo": "anio", "anio": 2025})
    assert response.status_code == 400


@pytest.fixture
def sources(monkeypatch):
    rows = [
        {
            "name": "Acme",
            "projects": 2,
            "revenue": 100,
            "cost": 40,
            "gross_profit": 60,
            "margin": 60,
            "pending": 1,
            "entries": {"private": 40},
        },
        {"name": "Beta", "revenue": None, "cost": None},
    ]
    monkeypatch.setattr(
        api, "load_account_profitability", lambda: {"accounts": rows}
    )
    monkeypatch.setattr(
        api,
        "cached_financial_snapshot",
        lambda: {
            "revenue": {"total": 100},
            "costs": {"cost": 40},
        },
    )


def test_existing_values_and_missing_data_are_preserved(client, sources):
    response = client.get(URL, {"periodo": "mes", "anio": 2026, "mes": 11})
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["accounts"][0]["cost"] == 40
    assert "entries" not in data["data"]["accounts"][0]
    assert data["data"]["accounts"][1]["cost"] is None
    assert data["meta"]["start"] == "2026-11-01"
    assert data["meta"]["end"] == "2026-11-30"


def test_own_catalog_does_not_change_the_existing_financial_reference(
    client, sources, enforced
):
    from apps.datastore.models import Client
    from apps.profitability.sources import save_source
    from core.data_cache import read_revision

    revision = read_revision()
    save_source("Clientes", [["Cliente"], ["Acme"], ["Beta"]])
    enforced(
        "ana",
        caps=frozenset({"view_costs"}),
        scope=AccessScope.limited(accounts=["Acme"]),
    )
    data = client.get(URL).json()["data"]
    assert data["accounts"][0]["cost"] == 40
    assert [row["name"] for row in data["client_catalog"]["accounts"]] == [
        "Acme"
    ]
    assert data["client_catalog"]["revision"] == 1
    assert data["clockify_from"] is None  # No local Clockify months yet.
    assert Client.objects.count() == 0
    assert read_revision() == revision


def test_foreign_accounts_and_company_totals_are_not_disclosed(
    client, sources, enforced
):
    enforced(
        "ana",
        caps=frozenset({"view_costs"}),
        scope=AccessScope.limited(accounts=["Acme"]),
    )
    data = client.get(URL).json()["data"]
    assert [row["name"] for row in data["accounts"]] == ["Acme"]
    assert data["totals"].keys() == {"can_review"}
    assert (
        client.get("/operativa/cuentas/estado/?nombre=Beta").status_code == 404
    )


def test_cost_capability_is_required(client, enforced):
    enforced("sin")
    assert client.get(URL).status_code == 403
    assert client.get("/operativa/cuentas/").status_code == 403


@pytest.mark.parametrize(
    "path",
    [
        "/operativa/cuentas/",
        "/operativa/cuentas/estado/?nombre=Acme",
        "/operativa/cuentas/proyecto/?nombre=Acme&id=A1",
    ],
)
def test_operations_owns_all_profitability_pages(client, path):
    import re

    response = client.get(path)
    nav = re.search(
        r'<nav class="nav".*?</nav>', response.content.decode(), re.S
    )[0]
    assert re.findall(r"<a\b[^>]*>(.*?)</a>", nav) == [
        "Resumen ejecutivo",
        "Operativa",
        "Comercial",
    ]
    assert response.context["active"] == "operativa"
    assert 'aria-current="page">Operativa</a>' in nav


@pytest.mark.parametrize(
    "old,new",
    [
        ("/rentabilidad/", "/operativa/cuentas/"),
        ("/rentabilidad/cuenta/", "/operativa/cuentas/estado/"),
        ("/rentabilidad/proyecto/", "/operativa/cuentas/proyecto/"),
    ],
)
def test_previous_links_keep_account_project_and_period(client, old, new):
    from urllib.parse import parse_qs, urlparse

    query = {
        "nombre": "Acme",
        "id": "A1",
        "periodo": "mes",
        "anio": "2026",
        "mes": "11",
    }
    response = client.get(old, query)
    assert response.status_code == 302
    assert urlparse(response.url).path == new
    assert parse_qs(urlparse(response.url).query) == {
        k: [v] for k, v in query.items()
    }


@pytest.mark.parametrize(
    "path",
    [
        "/operativa/cuentas/",
        "/operativa/cuentas/estado/?nombre=Acme",
        "/operativa/cuentas/proyecto/?nombre=Acme&id=AMK.004_CR",
    ],
)
def test_three_shells_have_external_assets_and_no_inline_styles(client, path):
    response = client.get(path)
    assert response.status_code == 200
    html = response.content.decode()
    assert "styles/pages/profitability.css" in html
    assert "scripts/pages/profitability/main.js" in html
    assert 'style="' not in html
    assert 'name="mode" value="lifecycle"' in html


def test_lifecycle_dates_require_unique_exact_project_and_account(
    client, sources, enforced
):
    SheetSnapshot.objects.create(
        name="MPB",
        synced_at=timezone.now(),
        rows=[
            ["ID", "CLIENTE", "INICIO", "FIN"],
            ["A1", "Acme", "2026-01-10", "2026-10-01"],
            ["B1", "Beta", "2026-02-01", "2026-11-01"],
            ["CONFLICT", "Acme", "2026-01-01", "2026-12-01"],
            ["CONFLICT", "Acme", "2026-02-01", "2026-12-01"],
        ],
    )
    enforced(
        "ana",
        caps=frozenset({"view_costs"}),
        scope=AccessScope.limited(accounts=["Acme"]),
    )
    dates = client.get(URL).json()["data"]["project_dates"]
    assert set(dates) == {"a1"}
    assert dates["a1"]["start"] == "2026-01-10"


def test_invalid_period_is_not_silently_replaced(client, sources):
    assert client.get(URL, {"periodo": "mes", "mes": 13}).status_code == 400


def test_unprepared_totals_use_existing_read_services(
    client, sources, monkeypatch
):
    monkeypatch.setattr(api, "cached_financial_snapshot", lambda: {})
    monkeypatch.setattr(
        "apps.portal.services.revenue.load_revenue", lambda: {"total": "100"}
    )
    monkeypatch.setattr(
        "apps.portal.services.revenue_costs.cost_summary", lambda: {"cost": 40}
    )
    data = client.get(URL).json()["data"]
    assert data["totals"]["revenue"]["total"] == "100"
    assert data["totals"]["costs"]["cost"] == 40


def test_incomplete_zero_is_not_presented_as_confirmed_cost(
    client, sources, monkeypatch
):
    monkeypatch.setattr(
        api,
        "load_account_profitability",
        lambda: {
            "accounts": [
                {
                    "name": "Pending",
                    "cost": 0,
                    "pending": 2,
                    "gross_profit": 100,
                    "margin": 100,
                },
                {
                    "name": "Confirmed zero",
                    "cost": 0,
                    "pending": 0,
                    "gross_profit": 100,
                    "margin": 100,
                },
            ]
        },
    )
    rows = client.get(URL).json()["data"]["accounts"]
    assert rows[0]["cost"] is None
    assert rows[0]["margin"] is None
    assert rows[1]["cost"] == 0


def test_project_financial_columns_use_the_local_financial_reader(
    client, monkeypatch
):
    from types import SimpleNamespace

    from django.http import JsonResponse

    monkeypatch.setattr(
        "apps.portal.api.screens.views.costos_revenue",
        lambda request: JsonResponse(
            {"projects": [{"id": "A1", "cost": 40, "complete": True}]}
        ),
    )
    source = SimpleNamespace(
        read_values=lambda name: [
            ["Status"],
            [
                "Collected",
                "Acme",
                "OP1",
                "RaaS",
                "A1",
                10,
                "2026-01-01",
                100,
                0.6,
            ],
        ]
    )
    monkeypatch.setattr(
        "apps.portal.services.financial_sources.financial_reader",
        lambda: source,
    )

    def forbidden():
        raise AssertionError(
            "The persistent financial read must not request Google"
        )

    monkeypatch.setattr("core.sheets.factory.build_sheet_repository", forbidden)
    data = client.get("/api/v1/costs/summary/").json()["data"]
    assert data["projects"][0]["revenue"] == 100
    assert data["projects"][0]["cost"] == 40


def test_operations_entry_replaces_the_account_picker(client):
    response = client.get("/operativa/")
    html = response.content.decode()
    assert 'href="/operativa/cuentas/"' in html
    assert 'id="ops-client"' not in html

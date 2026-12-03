"""Budgets are source-only and never inferred from revenue or sold margin."""

import pytest
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.portal.services.project_financial_budget import read_budget

pytestmark = pytest.mark.django_db
URL = "/api/v1/screens/proyectos/AMK.008_S5/presupuesto-financiero/"
HEADER = [
    "Status",
    "Cliente",
    "Nombre de la oportunidad",
    "Service Type",
    "Project ID",
    "Horas vendidas",
    "Fecha Revenue Ajustado",
    "USD Global Adj",
    "Gross Margin Comercial",
]
ROW = [
    "Confirmed",
    "Cliente",
    "Oportunidad",
    "RaaS",
    "AMK.008_S5",
    49,
    "2026-11-01",
    2000,
    0.6,
]


def source(*rows, budget_column=True):
    return SheetSnapshot.objects.update_or_create(
        name="DataRevenue",
        defaults={
            "rows": [
                HEADER
                + (["Presupuesto de costo (USD)"] if budget_column else []),
                *rows,
            ],
            "synced_at": timezone.now(),
            "row_count": len(rows) + 1,
        },
    )[0]


def test_current_source_has_no_cost_budget_and_no_derived_amount(client):
    source(ROW, budget_column=False)
    result = client.get(URL).json()["data"]
    assert result["budget"] is None
    assert "no incluye" in result["message"]
    assert result["sourceObservedAt"]
    assert "canEdit" not in result


def test_missing_source_is_explicit():
    assert read_budget("AMK.008_S5")["message"].startswith("Falta sincronizar")


def test_explicit_budget_repeats_once_and_tracks_sync_without_manual_rows(
    client,
):
    source([*ROW, "1000.25"], [*ROW, "1000.25"])
    result = client.get(URL).json()["data"]
    assert result["budget"]["amount"] == "1000.25"
    assert result["budget"]["currency"] == "USD"
    source([*ROW, 1500])
    assert client.get(URL).json()["data"]["budget"]["amount"] == "1500"
    assert read_budget("AMK.008_S4")["budget"] is None
    assert read_budget("AMK.008")["budget"] is None


@pytest.mark.parametrize("amount", [-1, "#REF!", "NaN", True, "invalido"])
def test_invalid_amount_is_not_zero(amount):
    source([*ROW, amount])
    assert read_budget("AMK.008_S5")["budget"] is None


def test_conflicting_values_or_opportunities_are_not_summed():
    source([*ROW, 1000], [*ROW, 2000])
    assert read_budget("AMK.008_S5")["budget"] is None
    other = ROW.copy()
    other[2] = "Otra venta"
    source([*ROW, 1000], [*other, 1000])
    assert read_budget("AMK.008_S5")["budget"] is None


def test_zero_is_explicit_and_canceled_rows_are_ignored():
    canceled = ROW.copy()
    canceled[0] = "Canceled"
    source([*ROW, 0], [*canceled, 500])
    assert read_budget("amk.008_s5")["budget"]["amount"] == "0"


def test_financial_access_required_and_post_not_supported(client, enforced):
    enforced("ops", caps=frozenset({"view_operations", "edit_operations"}))
    assert client.get(URL).status_code == 403
    enforced(
        "finance",
        caps=frozenset({"view_operations", "view_costs", "edit_operations"}),
    )
    assert client.get(URL).status_code == 200
    assert client.post(URL, {"amount": "100"}).status_code == 405


def test_limited_scope_is_denied(client, enforced):
    from apps.access.scope import AccessScope

    enforced(
        "limited",
        caps=frozenset({"view_operations", "view_costs"}),
        scope=AccessScope.limited(accounts=["Cliente"]),
    )
    assert client.get(URL).status_code == 403

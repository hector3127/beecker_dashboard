"""Country spelling and consolidation evidence must remain safe."""

import pytest

from apps.access.scope import AccessScope
from apps.datastore.models import Client
from apps.portal.models import FinancialAccountGroup
from apps.portal.services.financial_groups import (
    available,
    consolidate,
    group_name,
)

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "name,expected",
    [
        ("Nestlé México", "Nestlé"),
        ("Nestlle Venezuela", "Nestlé"),
        ("Arca Continental Perú", "Arca Continental"),
        ("Nestlé proveedores", None),
        ("Otra Arca Continental", None),
    ],
)
def test_brand_with_country(name, expected):
    assert group_name(name) == expected


def test_new_country_is_included_without_expanding_access():
    FinancialAccountGroup.objects.create(name="Nestlé")
    Client.objects.create(name="Nestlle Venezuela", key="nestlle venezuela")
    assert available(AccessScope.everything())[0]["members"] == [
        "Nestlle Venezuela"
    ]
    assert available(AccessScope.limited(accounts=["Nestlé México"])) == []


@pytest.mark.parametrize("second", [None, {"e1": 40}])
def test_missing_or_conflicting_evidence_is_pending(monkeypatch, second):
    monkeypatch.setattr(
        "apps.portal.services.opportunity_profitability.build_opportunities",
        lambda **kw: {
            "accounts": [
                {
                    "account": "A",
                    "period_revenue": 100,
                    "_ids": ["P1"],
                    "_entries": {"e1": 30},
                },
                {
                    "account": "B",
                    "period_revenue": 200,
                    "_ids": ["P1"],
                    "_entries": second,
                },
            ]
        },
    )
    result = consolidate({"members": ["A", "B"]}, [])
    assert result["partial"] is True
    assert result["revenue"] == 300
    assert result["projects"] == 1
    assert result["cost"] == 30


def test_list_replaces_countries_without_losing_other_accounts(monkeypatch):
    from apps.portal.services import financial_groups

    rows = [
        {
            "name": name,
            "revenue": 100,
            "cost": 20,
            "gross_profit": 80,
            "margin": 80,
            "pending": 0,
        }
        for name in ["A", "B", "Other"]
    ]
    monkeypatch.setattr(
        financial_groups,
        "consolidate",
        lambda group, rows: {
            **group,
            "revenue": 200,
            "cost": 30,
            "gross_profit": 170,
            "margin": 85,
            "partial": False,
            "projects": 1,
        },
    )
    result = financial_groups.grouped_rows(
        rows, [{"name": "Group", "members": ["A", "B"], "url": "/group/"}]
    )
    assert {r["name"] for r in result} == {"Group", "Other"}
    assert result[0]["is_group"] is True
    assert len(rows) == 3

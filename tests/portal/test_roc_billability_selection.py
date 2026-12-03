"""ROC exclusivo y conciliación de Facturabilidad con Especialidad."""

import pytest
from django.test import RequestFactory

from apps.portal import views
from apps.portal.services.facturability_loader import MonthSources
from tests.portal.test_views import facturable_gse

pytestmark = pytest.mark.django_db


def test_roc_selection_excludes_other_roles_and_defaults_stay_operational():
    sources = [
        MonthSources(
            "2026-11",
            facturable_gse(
                ("Ana", "DEV", "AER", 10), ("Luis", "ROC", "AER", 40)
            ),
        )
    ]
    request = RequestFactory().get("/", {"roles": "1", "rol": ["ROC", "DEV"]})
    scope, options = views._role_scope(request, sources, include_roc=True)
    assert scope[0] == frozenset({"roc"})
    assert [row.label for row in options if row.checked] == ["ROC"]
    default, _ = views._role_scope(
        RequestFactory().get("/"), sources, include_roc=True
    )
    assert "roc" not in default[0]


def test_roc_general_and_specialty_reconcile(monkeypatch):
    from apps.portal.models import RocClockifyEntry
    from tests.portal.test_roc_clockify import load

    load(monkeypatch)
    RocClockifyEntry.objects.update(billable=False)
    request = RequestFactory().get(
        "/", {"periodo": "mes", "mes": "2026-01", "roles": "1", "rol": "ROC"}
    )
    period = views._period(request)
    general = views.facturabilidad_data(request, period)
    specialty = views.especialidad_data(request, period)
    assert general["selected"] == specialty["selected"]
    assert general["selected"].capacity == 2560
    assert general["selected"].global_percent == 0
    RocClockifyEntry.objects.update(billable=True)
    general = views.facturabilidad_data(request, period)
    assert general["selected"].variable_hours == pytest.approx(901 / 3600)
    assert general["selected"].resources == 15


def test_roc_audit_matches_billable_metric(monkeypatch):
    from apps.portal.models import RocClockifyEntry
    from apps.portal.services.roc_billability import audit_month, month_metric
    from tests.portal.test_roc_clockify import load

    load(monkeypatch)
    RocClockifyEntry.objects.update(billable=True)
    detail = audit_month("2026-01")
    assert detail["ok"]
    assert detail["can_edit"] is False
    assert sum(r["hours"] for r in detail["projects"]) == pytest.approx(
        month_metric("2026-01").variable_hours
    )
    assert {r["role"] for r in detail["people"]} == {"ROC"}
    assert all(r["estimated"] is None for r in detail["people"])
    RocClockifyEntry.objects.update(billable=False)
    detail = audit_month("2026-01")
    assert not detail["projects"]
    assert sum(r["hours"] for r in detail["excluded"]) == pytest.approx(
        901 / 3600
    )


def test_operations_billing_roc_is_isolated_from_general(client, monkeypatch):
    from datetime import date

    from apps.portal.services import roc_billability
    from tests.portal.test_roc_clockify import load

    load(monkeypatch)
    monkeypatch.setattr(views.timezone, "localdate", lambda: date(2026, 1, 2))
    monkeypatch.setattr(views, "year_months", lambda month: ["2026-01"])
    monkeypatch.setattr(
        views,
        "published_months",
        lambda *a: pytest.fail("Usó cierre general para ROC"),
    )
    data = client.get(
        "/api/v1/screens/operativa/facturabilidad/?equipo=ROC"
    ).json()["data"]
    assert data["team"] == "ROC"
    assert (
        data["selected"]["global_percent"]
        == roc_billability.month_metric("2026-01").global_percent
    )
    assert len(data["months"]) == 1

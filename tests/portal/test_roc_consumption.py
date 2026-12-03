"""Reglas ROC autorizadas: clasificación exclusiva y residentes fuera."""

from copy import copy
from datetime import date

import pytest
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.portal.models import RocClockifyEntry
from apps.portal.services.roc_billability import audit_month, month_metric
from apps.portal.services.roc_consumption import category
from apps.portal.services.roc_installed import installed_roc
from apps.portal.services.roc_monthly_capacity import monthly_summary
from tests.portal.test_roc_clockify import load

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "project,tags,service,expected",
    [
        ("ROC.X.001", [], "SaaS", ("operation", "SaaS")),
        ("ROC.X.001", [], "AER ROC", ("operation", "AER ROC")),
        ("ROC.X.001", ["T&M"], "ROC", ("support", "TYM")),
        ("TYM.EST.002", ["Monitoreo"], "", ("support", "TYM")),
        ("tym.est.002", [], "", ("support", "TYM")),
        ("TYMX.EST.002", [], "", ("support", "Dev")),
        (
            "TYM.EST.002",
            ["Administrativas"],
            "",
            ("internal", "Administrativas"),
        ),
        ("AER.X.001", ["Garantía"], "AER", ("support", "Garantía")),
        ("IXB.X.001", [], "", ("support", "Dev")),
        (
            "Continuous Improvement Training",
            [],
            "",
            ("internal", "Improvement"),
        ),
        (
            "X",
            ["Continuos Improvement", "Internal Improvement"],
            "ROC",
            ("internal", "Improvement"),
        ),
        ("X", ["No facturables"], "ROC", ("internal", "No facturables")),
        (
            "X",
            ["Vacaciones", "Administrativas"],
            "",
            ("pending", "Etiquetas en conflicto"),
        ),
        ("X", ["TYM", "Garantía"], "", ("pending", "Etiquetas en conflicto")),
    ],
)
def test_exclusive_category(project, tags, service, expected):
    assert category(project, tags, service) == expected


def add_entry(**changes):
    entry = copy(RocClockifyEntry.objects.first())
    entry.pk = None
    entry.entry_id = "test-" + str(RocClockifyEntry.objects.count())
    for name, value in changes.items():
        setattr(entry, name, value)
    entry.save()
    return entry


def test_totals_reconcile_and_billable_does_not_become_an_activity(monkeypatch):
    load(monkeypatch)
    add_entry(
        project="Administrative Activities",
        tags=[],
        service="",
        duration_seconds=1800,
        billable=False,
    )
    add_entry(
        tags=["Continuous Improvement", "Internal Improvement"],
        duration_seconds=3600,
    )
    add_entry(tags=["TYM"], duration_seconds=500)
    add_entry(tags=["Garantía"], duration_seconds=600)
    dev = add_entry(
        project="IXB.OTHER.001",
        service="",
        tags=[],
        duration_seconds=700,
        billable=False,
    )
    add_entry(tags=["No facturables"], duration_seconds=800, billable=True)
    add_entry(
        user="Cesar Meza Hernandez", user_id="resident", duration_seconds=99999
    )
    data = monthly_summary("2026-01")
    assert data["actual"] == pytest.approx(
        (901 + 1800 + 3600 + 500 + 600 + 700 + 800) / 3600
    )
    assert data["entries"] == 7
    assert data["consumption"]["total"] == pytest.approx(data["actual"])
    assert sum(
        g["hours"] for g in data["consumption"]["groups"]
    ) == pytest.approx(data["actual"])
    parts = {
        item["key"]: item
        for g in data["consumption"]["groups"]
        for item in g["items"]
    }
    assert parts["internal:Improvement"]["hours"] == 1
    assert parts["internal:No facturables"]["hours"] == pytest.approx(
        800 / 3600
    )
    assert parts["support:Dev"]["hours"] == pytest.approx(
        dev.duration_seconds / 3600
    )
    assert month_metric("2026-01").fixed_hours + month_metric(
        "2026-01"
    ).variable_hours == pytest.approx(data["billable"])
    assert not any(
        p["name"] == "Cesar Meza Hernandez"
        for p in audit_month("2026-01")["people"]
    )
    assert RocClockifyEntry.objects.filter(user_id="resident").exists()


def test_residence_changes_use_month_band_without_changing_capacity(
    monkeypatch,
):
    run, _ = load(monkeypatch)
    run.end_date = date(2026, 2, 28)
    run.save()
    original = RocClockifyEntry.objects.get()
    original.user = "Johan Slam Caceres Brinez"
    original.user_id = "person"
    original.save()
    add_entry(month=date(2026, 2, 1), entry_date=date(2026, 2, 2))
    SheetSnapshot.objects.create(
        name="Bandas/rol",
        synced_at=timezone.now(),
        rows=[
            ["Nombre", "ROL", "ID Clockify", "Enero", "Febrero"],
            ["Johan Slam Caceres Briñez", "ROC", "person", "R", "A1"],
        ],
    )
    assert monthly_summary("2026-01")["actual"] == 0
    assert monthly_summary("2026-02")["actual"] == pytest.approx(901 / 3600)
    assert monthly_summary("2026-01")["capacity"] == 2560
    assert monthly_summary("2026-02")["capacity"] == 2400


def test_services_only_classifies_and_refreshes_without_reimport(monkeypatch):
    from apps.portal.api.serializers import services_catalog

    load(monkeypatch)
    sheet = SheetSnapshot.objects.get(name="Servicios")
    sheet.rows = [
        ["ROC ID", "Service", "enero"],
        ["ROC.AMK.001", "SaaS", 999999],
    ]
    sheet.save()
    catalog = services_catalog("2026-01")
    assert catalog["committed"] is None
    assert catalog["projects"] == {"ROC.AMK.001": "SAAS"}
    data = monthly_summary("2026-01")
    assert data["consumption"]["groups"][0]["items"][0][
        "hours"
    ] == pytest.approx(data["actual"])


def test_conflicting_service_is_pending_instead_of_inventing_dev(monkeypatch):
    load(monkeypatch)
    sheet = SheetSnapshot.objects.get(name="Servicios")
    sheet.rows.append(["ROC.AMK.001", "ROC"])
    sheet.save()
    data = monthly_summary("2026-01")
    pending = next(
        g for g in data["consumption"]["groups"] if g["key"] == "pending"
    )
    assert pending["hours"] == pytest.approx(data["actual"])
    assert pending["items"][1]["entries"] == 1
    support = next(
        g for g in data["consumption"]["groups"] if g["key"] == "support"
    )
    assert support["hours"] == 0


def test_category_detail_and_csv_reconcile_with_summary(
    client, settings, monkeypatch
):
    settings.ACCESS_ENFORCED = False
    settings.PORTAL_LOGIN_REQUIRED = False
    load(monkeypatch)
    add_entry(tags=["TYM"], duration_seconds=3600)
    add_entry(
        user="Cesar Meza Hernandez",
        user_id="resident",
        tags=["TYM"],
        duration_seconds=7200,
    )
    data = installed_roc("2026-01", "support:TYM")
    assert sum(p["total"] for p in data["personas"]) == 1
    assert {r["categoria"] for r in data["filas"]} == {"TYM"}
    response = client.get(
        "/api/v1/screens/capacidad/roc/",
        {"mes": "2026-01", "categoria": "support:TYM"},
    )
    assert sum(p["total"] for p in response.json()["data"]["personas"]) == 1
    csv = client.get(
        "/operativa/capacidad-roc/",
        {"mes": "2026-01", "categoria": "support:TYM", "formato": "csv"},
    ).content.decode("utf-8-sig")
    assert "Actividad ROC" in csv and "support,TYM" in csv
    assert "Cesar Meza" not in csv
    assert installed_roc("2026-01", "unknown")["filas"] == []


def test_missing_user_id_does_not_exclude_other_people(monkeypatch):
    load(monkeypatch)
    add_entry(user="Cesar Meza Hernandez", user_id="", duration_seconds=7200)
    add_entry(user="Otra persona ROC", user_id="", duration_seconds=3600)
    assert monthly_summary("2026-01")["actual"] == pytest.approx(901 / 3600 + 1)


def test_tym_project_without_tym_tag_reconciles_with_billable_audit(
    monkeypatch,
):
    load(monkeypatch)
    add_entry(
        project="TYM.EST.002",
        tags=["Hora extra"],
        service="",
        duration_seconds=3600,
    )
    add_entry(
        project="TYM.EST.002",
        tags=[],
        service="",
        duration_seconds=1800,
        billable=False,
    )
    data = monthly_summary("2026-01")
    support = next(
        g for g in data["consumption"]["groups"] if g["key"] == "support"
    )
    tym = next(item for item in support["items"] if item["label"] == "TYM")
    assert tym["hours"] == 1.5
    assert month_metric("2026-01").service_hours[0] == 1
    assert (
        sum(
            p["hours"]
            for p in audit_month("2026-01")["projects"]
            if p["service"] == "TYM"
        )
        == 1
    )
    assert sum(
        g["hours"] for g in data["consumption"]["groups"]
    ) == pytest.approx(data["actual"])

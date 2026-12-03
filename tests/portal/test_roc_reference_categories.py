"""Clasificación anual por catálogo GSE y registros originales de Clockify."""

from copy import copy
from datetime import date

import pytest
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.portal.models import RocClockifyEntry
from apps.portal.services.roc_consumption import (
    category,
    filter_category,
    project_categories,
)
from apps.portal.services.roc_installed import installed_roc
from apps.portal.services.roc_monthly_capacity import (
    capacity_entries,
    monthly_summary,
)
from tests.portal.test_roc_clockify import load

pytestmark = pytest.mark.django_db


def activity_catalog(*rows):
    return SheetSnapshot.objects.create(
        name="CatalagoProyectos",
        synced_at=timezone.now(),
        rows=[
            ["Operaciones", "Tipo de Proyecto", "ID_Proyecto", "Budget"],
            *rows,
        ],
    )


@pytest.mark.parametrize(
    "project,tags,expected",
    [
        ("Innovación y Desarrollo", ["Desarrollo"], "Improvement"),
        ("Internal Improvement", [], "Improvement"),
        ("Onboarding Training", ["Capacitación"], "Improvement"),
        ("No Laborable / Feriado", ["Festivo", "Stopper"], "Administrativas"),
        ("Quality Assurance", [], "Administrativas"),
        ("Commercial Activities", [], "Pre-Venta"),
        ("Internal Tools and Support", ["Stopper"], "Sin Asignación"),
        ("Incapacidad", ["Stopper"], "Vacaciones"),
    ],
)
def test_reference_project_equivalences(project, tags, expected):
    assert category(project, tags, "ROC") == ("internal", expected)


def test_warranty_project_does_not_require_warranty_tag():
    assert category("Garantía", ["Monitoreo"], "") == ("support", "Garantía")


def test_project_catalog_distinguishes_internal_activity_from_billing():
    activity_catalog(
        ["Internos", "No Facturables", "ROC.NYB.001", 999999],
        ["Proyectos", "No Facturables", "AIN.000", 999999],
        ["Internos", "", "Innovación y Desarrollo", 999999],
        ["Proyectos", "Facturable", "SAAS.INTERNAL_COORDINATION", 999999],
    )
    catalog = project_categories()
    assert category("ROC.NYB.001", [], "ROC", catalog) == (
        "internal",
        "Internos",
    )
    assert category("AIN.000", [], "ROC", catalog) == (
        "internal",
        "No facturables",
    )
    assert category("Innovación y Desarrollo", [], "", catalog) == (
        "internal",
        "Improvement",
    )
    # No se inventa una equivalencia interna por la palabra INTERNAL.
    assert category("SAAS.INTERNAL_COORDINATION", [], "SaaS", catalog) == (
        "operation",
        "SaaS",
    )
    assert category("AIN.0000", [], "ROC", catalog) == ("operation", "ROC")
    assert category(" AIN.000 ", [], "", catalog) == (
        "internal",
        "No facturables",
    )


def test_duplicate_catalog_conflicts_are_visible_not_counted_twice():
    activity_catalog(
        ["Proyectos", "Facturable", "AIN.000"],
        ["Proyectos", "No Facturables", "ain.000"],
        ["Training", "", "SPECIAL"],
        ["Internos", "", "ROC.NYB.001"],
        ["Internos", "No Facturables", "ROC.NYB.001"],
    )
    catalog = project_categories()
    assert category("AIN.000", [], "ROC", catalog) == (
        "pending",
        "Catálogo en conflicto",
    )
    assert category("SPECIAL", [], "ROC", catalog) == (
        "pending",
        "Categoría sin equivalencia",
    )
    assert category("ROC.NYB.001", [], "", catalog) == ("internal", "Internos")


def test_catalog_refresh_reclassifies_existing_hours_without_import(
    monkeypatch,
):
    load(monkeypatch)
    original = RocClockifyEntry.objects.get()
    original.project = "AIN.000"
    original.description = "Trabajo del cliente sobre vacaciones"
    original.billable = True
    original.save()
    sheet = activity_catalog(["Proyectos", "No Facturables", "AIN.000"])
    data = monthly_summary("2026-01")
    internal = next(
        g for g in data["consumption"]["groups"] if g["key"] == "internal"
    )
    assert internal["hours"] == data["actual"] == data["billable"]
    assert (
        installed_roc("2026-01", "internal:No facturables")["filas"][0][
            "categoria"
        ]
        == "No facturables"
    )
    sheet.rows[1][0] = "Internos"
    sheet.save()
    assert (
        filter_category(capacity_entries(), "internal:No facturables").count()
        == 0
    )
    assert filter_category(capacity_entries(), "internal:Internos").count() == 1
    assert RocClockifyEntry.objects.get().description == original.description


def test_all_covered_months_reconcile_categories_without_changing_billable(
    monkeypatch,
):
    run, _ = load(monkeypatch)
    run.end_date = date(2026, 11, 25)
    run.save()
    template = RocClockifyEntry.objects.get()
    RocClockifyEntry.objects.all().delete()
    activity_catalog(
        ["Proyectos", "No Facturables", "AIN.000"],
        ["Internos", "No Facturables", "ROC.NYB.001"],
    )
    samples = [
        ("ROC.AMK.001", [], True, "operation:RaaS"),
        ("AIN.000", [], True, "internal:No facturables"),
        ("ROC.NYB.001", [], False, "internal:Internos"),
        (
            "Innovación y Desarrollo",
            ["Desarrollo"],
            True,
            "internal:Improvement",
        ),
        (
            "No Laborable / Feriado",
            ["Stopper"],
            False,
            "internal:Administrativas",
        ),
        ("Garantía", ["Monitoreo"], False, "support:Garantía"),
        ("TYM.EST.002", [], False, "support:TYM"),
        ("OTHER.001", [], False, "support:Dev"),
        ("Ausencia", [], False, "internal:Vacaciones"),
        ("Incidentes de servicios", [], False, "internal:Sin Asignación"),
        ("Pre-Ventas", [], True, "internal:Pre-Venta"),
    ]
    entries = []
    for month in range(1, 12):
        for index, (project, tags, billable, _expected) in enumerate(samples):
            entry = copy(template)
            entry.pk = None
            entry.entry_id = f"{month}-{index}"
            entry.project = project
            entry.tags = tags
            entry.billable = billable
            entry.month = date(2026, month, 1)
            entry.entry_date = date(2026, month, 2)
            entry.duration_seconds = 901 + index
            entries.append(entry)
    RocClockifyEntry.objects.bulk_create(entries)
    for month in range(1, 12):
        key = f"2026-{month:02}"
        data = monthly_summary(key)
        assert data["actual"] == pytest.approx(
            sum(901 + i for i in range(len(samples))) / 3600
        )
        assert data["consumption"]["total"] == pytest.approx(data["actual"])
        assert sum(
            g["hours"] for g in data["consumption"]["groups"]
        ) == pytest.approx(data["actual"])
        assert data["billable"] == pytest.approx(
            sum(901 + i for i, sample in enumerate(samples) if sample[2]) / 3600
        )
        for index, sample in enumerate(samples):
            selected = filter_category(capacity_entries(key), sample[3])
            assert list(selected.values_list("entry_id", flat=True)) == [
                f"{month}-{index}"
            ]
    assert monthly_summary("2026-12")["actual"] is None


def test_category_csv_matches_installed_detail(client, settings, monkeypatch):
    settings.ACCESS_ENFORCED = False
    settings.PORTAL_LOGIN_REQUIRED = False
    load(monkeypatch)
    RocClockifyEntry.objects.update(project="AIN.000", billable=True)
    activity_catalog(["Proyectos", "No Facturables", "AIN.000"])
    response = client.get(
        "/operativa/capacidad-roc/",
        {
            "mes": "2026-01",
            "categoria": "internal:No facturables",
            "formato": "csv",
        },
    )
    assert response.status_code == 200
    text = response.content.decode("utf-8-sig")
    assert "internal,No facturables" in text
    assert "AIN.000" in text

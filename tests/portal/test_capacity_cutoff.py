"""Corte de noviembre y altas sin listas manuales de personas."""

from datetime import date
from types import SimpleNamespace

import pytest
from django.utils import timezone

from apps.capacidad.services import team_capacity
from apps.datastore.models import ClockifyMonthSync, ClockifyTimeEntry, SyncRun
from apps.portal.services.capacity_cutoff import (
    cut_roster,
    cutoff_for,
    seconds_at_cutoff,
)


def test_jhoan_role_transfer_preserves_only_first_half_october():
    from apps.portal.services.capacity_adjustments import (
        apply_capacity_adjustments,
    )
    from apps.portal.services.holidays import count_business_days

    source = [
        {"nombre": "Jhoan Ahumada Rivera", "rol": "ROC", "capacidad_horas": 160}
    ]
    october = apply_capacity_adjustments(source, "2026-10")[0]
    assert october["rol"] == "DEV"
    assert october["capacidadFin"] == "2026-10-15"
    assert (
        october["capacidad_horas"]
        == count_business_days("2026-10", date(2026, 10, 15)) * 8
    )
    november = apply_capacity_adjustments(source, "2026-11")[0]
    assert november["rol"] == "ROC"
    assert "capacidadFin" not in november


def test_cutoff_only_affects_its_month_and_clips_the_crossing_entry(settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-20T23:00:00-06:00"
    assert cutoff_for("2026-10") is None
    cutoff = cutoff_for("2026-11")
    assert (
        seconds_at_cutoff(
            {
                "start": "2026-11-20T22:30:00-06:00",
                "duration_seconds": 7200,
            },
            cutoff,
        )
        == 1800
    )
    assert (
        seconds_at_cutoff(
            {
                "start": "2026-11-20T23:15:00-06:00",
                "duration_seconds": 3600,
            },
            cutoff,
        )
        == 0
    )


def test_tenure_capacity_uses_actual_business_days_until_cut(settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-20T23:00:00-06:00"
    result = cut_roster(
        {
            "plantilla": [
                {"nombre": "Anterior", "capacidad_horas": 160},
                {
                    "nombre": "Ulises",
                    "capacidad_horas": 80,
                    "capacidadInicio": "2026-11-16",
                },
                {"nombre": "Excluido", "capacidad_horas": 0},
            ]
        },
        "2026-11",
    )
    assert [p["capacidad_horas"] for p in result["plantilla"]] == [112, 32, 0]


@pytest.mark.django_db
def test_november_does_not_require_person_to_be_in_old_name_list(
    monkeypatch, settings
):
    from apps.gse.services.catalog import Catalog

    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-20T23:00:00-06:00"
    names = [
        "Ulises Reyes Altamirano",
        "Jasiel Mephiboset Lagunas Arango",
        "Rodolfo Hernandez Figueroa",
    ]
    people = [
        {
            "name": n,
            "role": "Dev",
            "band": "B3",
            "clockify_id": str(i),
            "capacity_hours": 80 if i == 0 else 160,
            **({"capacity_start": "2026-11-16"} if i == 0 else {}),
        }
        for i, n in enumerate(names)
    ]
    monkeypatch.setattr(
        "apps.portal.services.capacity_roster.operations_roster",
        lambda *a: people,
    )
    monkeypatch.setattr(
        "apps.gse.services.catalog.load_catalog", lambda *a: Catalog()
    )
    monkeypatch.setattr(
        team_capacity,
        "ProjectInfo",
        lambda *a: SimpleNamespace(
            lookup=lambda *a: ("", "Proyecto"),
            dates=lambda *a: (False, "", ""),
        ),
    )
    run = SyncRun.objects.create(kind="test")
    ClockifyMonthSync.objects.create(
        month=date(2026, 11, 1),
        entries_count=3,
        total_seconds=18000,
        synced_at=timezone.now(),
        run=run,
    )
    for index, day in enumerate([20, 23]):
        ClockifyTimeEntry.objects.create(
            entry_id=str(index),
            project_id="p",
            project_name="AER.001",
            user_id="0",
            user_name=names[0],
            month=date(2026, 11, 1),
            entry_date=date(2026, 11, day),
            start=f"2026-11-{day}T22:30:00-06:00",
            billable=True,
            duration_seconds=7200,
        )
    report = team_capacity.build_team_capacity(
        object(), "2026-11", range_data=True
    )
    assert report["resumen"]["personas"] == 3
    assert report["resumen"]["registradas"] == 0.5
    assert all(day <= "2026-11-20" for day in report["daily_billable"])
    # Se conserva en la base el registro posterior al corte.
    assert ClockifyTimeEntry.objects.count() == 2

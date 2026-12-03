"""Categorías de consumo y capacidad transcurrida del mes actual."""

from datetime import date

from django.core.cache import cache

from apps.portal.services import operational_sources
from apps.portal.services.operations_live import capacity_categories


def test_categories_merge_improvements_and_preserve_every_hour():
    rows = [
        ("AER.001", "Proyecto", 10),
        ("Administrative Activities", "", 2),
        ("Continuous Improvement Training", "", 3),
        ("Vacaciones", "Vacaciones", 4),
        ("Internal Improvement", "", 5),
        ("TYM.NYB.009", "Interno", 6),
        ("Sin asignación", "Sin Asignación", 7),
        ("Mandatory Training", "", 8),
        ("ROC.NEW.001", "", 1),
    ]
    categories = capacity_categories(
        {
            "filas": [
                {
                    "idProyecto": pid,
                    "proyecto": pid,
                    "concepto": concept,
                    "total": hours,
                }
                for pid, concept, hours in rows
            ]
        }
    )
    assert {r["label"]: r["hours"] for r in categories} == {
        "Proyectos": 11,
        "Administrativas": 2,
        "Improvement": 8,
        "Vacaciones": 4,
        "Internos": 14,
        "Sin Asignación": 7,
    }
    assert sum(r["hours"] for r in categories) == sum(r[2] for r in rows)


def test_current_card_uses_cut_capacity_without_changing_old_months(
    monkeypatch, settings
):
    settings.OPERATIONS_CAPACITY_CUTOFF = "2026-11-23T23:00:00-06:00"
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 24)
    )
    monkeypatch.setattr(
        operational_sources, "build_sheet_repository", lambda: None
    )

    def team(reader, month):
        return {
            "mes": month,
            "jornada": 8,
            "diasHabiles": 20,
            "personas": [
                {"nombre": "Ana", "capacidadHoras": 160, "total": 100}
            ],
            "resumen": {
                "personas": 1,
                "conHoras": 1,
                "base": 160,
                "registradas": 100,
                "facturables": 80,
                "saldo": 60,
                "sobreJornada": 0,
            },
            "filas": [
                {"idProyecto": "AER.001", "concepto": "Proyecto", "total": 100}
            ],
        }

    monkeypatch.setattr(operational_sources, "build_team_capacity", team)
    cache.clear()
    current = operational_sources.legacy_capacity("2026-11")
    assert current["base"] == 120 and current["available"] == 20
    assert current["cutoff"] == "2026-11-23T23:00:00-06:00"
    assert current["consumed"] == 100
    old = operational_sources.legacy_capacity("2026-10")
    assert old["base"] == 160 and old["available"] == 60
    assert old["cutoff"] is None

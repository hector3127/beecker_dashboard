"""FTE T&M: horas por terminar redondeadas / 168, a una decimal."""

from datetime import date
from types import SimpleNamespace

import pytest

from apps.portal.services.eva1 import build_eva1_view
from apps.portal.services.operational_sources import renewal_fte


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 18)
    )


@pytest.mark.parametrize(
    ("finish", "etc", "expected"),
    [
        ("2026-11-13", 32.75, 0),
        ("2026-11-30", 244.92, 1.5),
        ("2026-12-31", 206.34, 1.2),
        ("31/12/26", 110.5, 0.7),
        ("2026-11-18", 32.75, 0.2),
        ("2026-11-19", 8.5, 0.1),
        ("2026-11-19", -8, 0),
        ("2026-11-19", None, None),
        ("2026-11-13", None, 0),
        ("", 32.75, None),
    ],
)
def test_confirmed_formula(finish, etc, expected):
    assert (
        renewal_fte(SimpleNamespace(service="T&M", end=finish, etc=etc))
        == expected
    )


def test_aer_assignment_is_preserved():
    assert renewal_fte(SimpleNamespace(service="AER", fte=2.5)) == 2.5


def test_live_table_and_manager_totals_share_the_four_project_values():
    rows = [
        dict(
            idProyecto=pid,
            servicio="T&M",
            fechaFin=finish,
            etc=etc,
            fte=99,
            deliveryManager="DM",
        )
        for pid, finish, etc in [
            ("TYM.INA.003", "2026-11-13", 32.75),
            ("TYM.EST.002", "2026-11-30", 244.92),
            ("TYM.CCO.002", "2026-12-31", 206.34),
            ("TYM.RIM.001", "2026-12-31", 110.50),
        ]
    ]
    live = build_eva1_view(rows, remaining_fte=True)
    assert {p.project_id: p.fte for p in live.projects} == {
        "TYM.INA.003": 0,
        "TYM.EST.002": 1.5,
        "TYM.CCO.002": 1.2,
        "TYM.RIM.001": 0.7,
    }
    assert live.total_fte == pytest.approx(3.4)
    assert live.managers[0].total_fte == pytest.approx(3.4)
    historical = build_eva1_view(rows)
    assert all(p.fte == 99 for p in historical.projects)

"""Importes por proyecto en el rango elegido sin copiar oportunidades."""

from datetime import date
from types import SimpleNamespace

from apps.portal.services.executive_period import applied, parse
from apps.portal.services.project_financial_columns import enrich


def test_exact_ids_selected_range_statuses_and_weighted_margin(monkeypatch):
    monkeypatch.setattr(
        "django.utils.timezone.localdate",
        lambda: date(2026, 11, 4),
    )
    rows = [["Status"]] + [
        [
            status,
            account,
            "Same opportunity",
            "RaaS",
            pid,
            0,
            day,
            amount,
            margin,
        ]
        for status, account, pid, day, amount, margin in [
            ("Confirmed", "Aramark", "RAAS.AMK.001", "2026-01-31", 100, 0.5),
            ("Collected", "Aramark", "RAAS.AMK.001", "2026-02-28", 300, 0.7),
            ("Confirmed", "Aramark", "ROC.AMK.001", "2026-02-28", 900, 0.8),
            ("Confirmed", "Other", "RAAS.AMK.001", "2026-02-28", 500, 0.9),
            ("Confirmed", "Aramark", "RAAS.AMK.001", "2026-11-30", 1000, 0.9),
        ]
    ]
    reader = SimpleNamespace(read_values=lambda name: rows)
    projects = [
        {"id": "RAAS.AMK.001", "cost": 100, "complete": True},
        {"id": "ROC.AMK.001", "cost": 450, "complete": False},
        {"id": "AMK.000", "cost": 20, "complete": True},
    ]
    with applied(
        parse(
            {"periodo": "rango", "desde": "2026-01-01", "hasta": "2026-10-31"}
        )
    ):
        enrich(projects, reader, "Aramark")
    a, b, inv = projects
    assert a["bookings"] == a["operated_revenue"] == 400
    assert a["invoiced"] == a["collected"] == 300
    assert a["sold_margin"] == 65 and a["margin"] == 75
    assert a["deviation_pp"] == 10
    assert b["bookings"] == 900 and b["margin"] == 50
    assert inv["bookings"] == 0 and inv["gross_profit"] == -20
    assert inv["sold_margin"] is None and inv["investment"]


def test_current_month_keeps_bookings_and_separates_future_operation(
    monkeypatch,
):
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 19)
    )
    reader = SimpleNamespace(
        read_values=lambda name: [
            ["Status"],
            ["Collected", "Acme", "OP", "RaaS", "P1", 0, "2026-11-18", 50, 0.5],
            ["Confirmed", "Acme", "OP", "RaaS", "P1", 0, "2026-11-30", 70, 0.5],
        ]
    )
    projects = [{"id": "P1", "cost": 20, "complete": True}]
    with applied(
        parse(
            {"periodo": "rango", "desde": "2026-11-01", "hasta": "2026-11-30"}
        )
    ):
        enrich(projects, reader, "Acme")
    assert projects[0]["bookings"] == 120
    assert projects[0]["operated_revenue"] == 50
    assert projects[0]["collected"] == 50

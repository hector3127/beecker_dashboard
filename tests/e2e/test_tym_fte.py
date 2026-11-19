"""FTE T&M calculado en la tabla vigente y sus totales."""

from datetime import date

import pytest
from playwright.sync_api import expect

from apps.portal.services.eva1 import build_eva1_view
from apps.portal.services.eva_loader import Eva1Load

pytestmark = pytest.mark.django_db(transaction=True)


def test_live_fte_values_and_total(portal, datos, monkeypatch):
    monkeypatch.setattr(
        "django.utils.timezone.localdate", lambda: date(2026, 11, 18)
    )
    rows = [
        dict(
            idProyecto=pid,
            servicio="T&M",
            fechaFin=finish,
            fechaInicio="2026-06-01",
            etc=etc,
            budget=500,
            burn=500 - etc,
            fte=99,
            deliveryManager="DM",
            cliente="Cliente",
            nombre=pid,
        )
        for pid, finish, etc in [
            ("TYM.INA.003", "2026-11-13", 32.75),
            ("TYM.EST.002", "2026-11-30", 244.92),
            ("TYM.CCO.002", "2026-12-31", 206.34),
            ("TYM.RIM.001", "2026-12-31", 110.50),
        ]
    ]
    monkeypatch.setattr(
        "apps.portal.views.load_eva1",
        lambda *a, **kw: Eva1Load(
            view=build_eva1_view(rows, remaining_fte=True), error=""
        ),
    )
    portal.goto(portal.base + "/operativa/eva-3/")
    for pid, value in [
        ("TYM.INA.003", "0"),
        ("TYM.EST.002", "1.5"),
        ("TYM.CCO.002", "1.2"),
        ("TYM.RIM.001", "0.7"),
    ]:
        expect(
            portal.locator(f'tr[data-project="{pid}"] td').nth(4)
        ).to_have_text(value)
    expect(portal.locator(".evi-617963 table tr.tot td").last).to_have_text(
        "3.4"
    )

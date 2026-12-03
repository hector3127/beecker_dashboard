"""Monthly hours layout, selection, CSV and pending state remain usable."""

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_monthly_report_layout_and_selection(portal, datos, width):
    months = [
        dict(label=name, partial=i == 11)
        for i, name in enumerate(
            [
                "Ene",
                "Feb",
                "Mar",
                "Abr",
                "May",
                "Jun",
                "Jul",
                "Ago",
                "Sep",
                "Oct",
                "Nov",
                "Dic",
            ]
        )
    ]
    known = dict(
        id="AER.MCC.004",
        name="Célula Backlog",
        issue="",
        known_hours=12345.75,
        partial=False,
        cells=[dict(hours=1028.8125, partial=False) for _ in months],
    )
    pending = dict(
        id="PENDING",
        name="Vínculo pendiente",
        issue="Proyecto sin vínculo confirmado",
        known_hours=0,
        partial=True,
        cells=[dict(hours=None, partial=True) for _ in months],
    )
    data = dict(
        client="Heineken Mexico",
        year=2026,
        start="2026-01-01",
        end="2026-12-01",
        months=months,
        projects=[known, pending],
        totals=[dict(hours=1028.8125, partial=True) for _ in months],
        known_hours=12345.75,
        partial=True,
        synced_at="2026-12-01T23:00:00-06:00",
    )
    portal.route(
        "**/api/v1/screens/cuenta/horas/**",
        lambda r: r.fulfill(
            content_type="application/json",
            body=json.dumps({"data": data, "meta": {}}),
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(
        portal.base
        + "/cuenta/heineken-mexico/horas/?nombre=Heineken+Mexico&anio=2026"
    )
    expect(portal.locator("#hours-summary")).to_contain_text("12,346 h*")
    expect(portal.locator(".hours-missing").first).to_have_text("Pendiente")
    expect(portal.locator("#hours-status")).to_have_attribute(
        "data-partial", "true"
    )
    assert not portal.evaluate(
        "document.documentElement.scrollWidth > innerWidth+1"
    )
    folder = Path("outputs/account-hours-20261201")
    folder.mkdir(exist_ok=True, parents=True)
    portal.screenshot(path=str(folder / f"hours-{width}.png"), full_page=True)
    portal.locator("#hours-project-summary").click()
    portal.get_by_role(
        "checkbox", name="AER.MCC.004 · Célula Backlog", exact=True
    ).check()
    expect(portal.locator("#hours-project-summary")).to_have_text(
        "1 proyecto seleccionado"
    )
    assert "proyecto=AER.MCC.004" in portal.locator(
        "#hours-download"
    ).get_attribute("href")
    expect(portal.locator("#hours-table tbody tr")).to_have_count(1)
    portal.locator("#hours-clear-projects").click()
    expect(portal.locator("#hours-table tbody tr")).to_have_count(2)
    portal.locator("#hours-project-summary").click()
    portal.locator(".hours-help > summary").click()
    expect(portal.locator(".hours-help")).to_have_attribute("open", "")
    expect(
        portal.get_by_text("Las cifras se redondean", exact=False)
    ).to_be_visible()

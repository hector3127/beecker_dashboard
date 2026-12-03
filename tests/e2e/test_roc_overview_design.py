"""ROC conserva cifras y accesos con una distribución legible y adaptable."""

from copy import deepcopy
from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect

from apps.portal.models import RocMonthlyBudget
from tests.e2e.conftest import watch
from tests.e2e.test_eva4 import loads as loads

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def roc_overview(datos, monkeypatch, settings):
    from apps.portal.services import eva4, roc_monthly_capacity, roc_summary
    from tests.portal.test_eva4 import HEADER, row

    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    groups = []
    for key, label, items in [
        (
            "operation",
            "Operación ROC",
            [("SaaS", 299), ("AER ROC", 71), ("ROC", 1234), ("RaaS", 695)],
        ),
        (
            "internal",
            "Carga operativa",
            [
                ("Improvement", 109),
                ("No facturables", 15),
                ("Vacaciones", 0),
                ("Pre-Venta", 2),
                ("Internos", 8),
                ("Sin Asignación", 46),
                ("Administrativas", 58),
            ],
        ),
        (
            "support",
            "Apoyo a otras áreas",
            [("TYM", 266), ("Dev", 309), ("Garantía", 0)],
        ),
    ]:
        groups.append(
            {
                "key": key,
                "label": label,
                "hours": sum(v for _, v in items),
                "entries": 240,
                "items": [
                    {
                        "key": f"{key}:{name}",
                        "label": name,
                        "hours": value,
                        "entries": 10,
                    }
                    for name, value in items
                ],
            }
        )
    for month in range(1, 13):
        RocMonthlyBudget.objects.update_or_create(
            month=date(2026, month, 1),
            defaults={
                "total_hours": 2666,
                "services": {
                    "SaaS": 791,
                    "AER ROC": 84,
                    "ROC": 986,
                    "RaaS": 721,
                },
                "source": "Fixture ROC",
            },
        )

    def summary(month):
        missing = month == "2026-12"
        consumption = {"groups": deepcopy(groups), "total": 3112}
        return {
            "month": month,
            "capacity": 2688,
            "actual": None if missing else 3112,
            "working_days": 21,
            "hours_per_day": 8,
            "resources": 16,
            "services": {},
            "consumption": None if missing else consumption,
            "cut": None if missing else month + "-26",
            "partial": True,
            "billable": 2800,
            "difference": None if missing else -424,
            "entries": 1200,
            "people_with_hours": 16,
        }

    monkeypatch.setattr(roc_monthly_capacity, "monthly_summary", summary)
    monkeypatch.setattr(roc_summary, "monthly_summary", summary)
    rows = [HEADER]
    for index, finish in enumerate(
        ["2026-11-15", "2026-12-01", "2026-12-20", "2027-01-10"]
    ):
        item = row(str(index), finish=finish)
        item[2] = f"ROC.PROYECTO.{index + 1:03}"
        rows.append(item)
    rows.append(row("suspended", status="Suspendido", finish=""))
    report = eva4.build_eva4(rows, date(2026, 11, 26))
    for process, balance in zip(
        report["active_processes"], [-4, 10, 15, None], strict=True
    ):
        process["hours_balance"] = balance
    report["month"] = "2026-11"
    monkeypatch.setattr(eva4, "load_eva4", lambda *args: report)


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_roc_overview_layout_and_category_links(portal, roc_overview, width):
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/?servicio=ROC")
    expect(portal.locator(".roc-service-budget-table tbody tr")).to_have_count(
        4
    )
    portal.get_by_role("combobox", name="Mes del resumen ROC").select_option(
        "2026-11"
    )
    primary = portal.locator(".roc-executive-summary")
    expect(primary.locator(".ops-metric")).to_have_count(6)
    expect(primary.locator(".ops-metric-head > span:last-child")).to_have_text(
        [
            "Procesos activos",
            "Próximos a renovar",
            "FTE ROC",
            "Budget",
            "Burn",
            "ETC",
        ]
    )
    expect(primary.locator('[data-metric="Budget"] .ops-value')).to_have_text(
        "2,666 h"
    )
    expect(primary.locator('[data-metric="Burn"] .ops-value')).to_have_text(
        "3,112 h"
    )
    expect(primary.locator('[data-metric="ETC"] .ops-value')).to_have_text(
        "-446 h"
    )
    expect(portal.locator(".roc-management")).to_have_count(0)
    expect(portal.locator("#ops-metrics")).not_to_contain_text("Sin medición")
    expect(
        portal.locator('#ops-metrics [data-metric="Procesos suspendidos"]')
    ).to_have_count(0)
    expect(
        portal.locator('#ops-metrics [data-metric="Procesos sobre su límite"]')
    ).to_have_count(0)
    expect(portal.locator("#ops-health > .roc-report-card")).to_have_count(2)
    consumption_card = portal.get_by_role(
        "region", name="Distribución del consumo", exact=True
    )
    services_card = portal.get_by_role(
        "region", name="Servicios y renovaciones", exact=True
    )
    assert (
        services_card.bounding_box()["y"]
        >= consumption_card.bounding_box()["y"]
        + consumption_card.bounding_box()["height"]
        + 16
    )
    assert (
        portal.locator("#ops-health").evaluate(
            "e => getComputedStyle(e).backgroundColor"
        )
        == "rgba(0, 0, 0, 0)"
    )
    info = primary.get_by_role("button", name="Información de ETC")
    info.click()
    expect(primary.get_by_role("tooltip")).to_be_visible()
    expect(primary.get_by_role("tooltip")).to_contain_text("Budget menos Burn")
    portal.keyboard.press("Escape")
    expect(primary.get_by_role("tooltip")).to_be_hidden()
    expect(portal.locator(".roc-consumption-total strong")).to_have_text(
        "3,112 h"
    )
    expect(portal.locator(".roc-consumption-percent.is-over")).to_have_text(
        "125%"
    )
    expect(portal.locator(".roc-budget-warning,.roc-budget-note")).to_have_count(0)
    expect(portal.locator(".roc-hours-group.is-internal li")).to_have_count(7)
    expect(
        portal.locator(".roc-service-overview .roc-overview-panel")
    ).to_have_count(2)
    first = portal.locator(
        ".roc-consumption-comparison > section"
    ).first.bounding_box()
    second = portal.locator(
        ".roc-consumption-comparison > section"
    ).last.bounding_box()
    if width > 900:
        assert abs(first["y"] - second["y"]) < 2
        assert abs(first["width"] - second["width"]) < 2
    else:
        assert second["y"] >= first["y"] + first["height"]

    details = portal.locator("#ops-capacity-details .roc-capacity-categories")
    expect(details.locator("a")).to_have_count(7)
    improvement = details.get_by_role(
        "link", name="Ver registros de Improvement", exact=True
    )
    expect(improvement).to_contain_text("109 h")
    expect(improvement).to_have_attribute(
        "href",
        "/operativa/capacidad-roc/?mes=2026-11&categoria=internal%3AImprovement",
    )
    expect(
        details.get_by_role(
            "link", name="Ver registros de Vacaciones", exact=True
        )
    ).to_contain_text("0 h")
    expect(
        portal.locator("#ops-capacity-details .capacity-detail-row")
    ).to_have_count(9)
    expect(portal.locator(".roc-capacity-internal")).to_have_count(0)
    expect(
        portal.locator(".capacity-main .capacity-cut-summary")
    ).to_contain_text("2,688 h")
    expect(portal.locator(".capacity-stats")).to_contain_text(
        "Horas no facturables"
    )
    assert (
        portal.locator(".capacity-detail-panel").evaluate(
            "e => getComputedStyle(e).justifyContent"
        )
        == "center"
    )

    november = portal.locator(".roc-chart-month.is-selected")
    november.focus()
    expect(portal.locator(".roc-chart-tooltip")).to_contain_text("3,112 h")
    expect(portal.locator(".roc-chart-tooltip")).to_contain_text(
        "noviembre de 2026"
    )
    portal.keyboard.press("Escape")
    expect(portal.locator(".roc-chart-tooltip")).to_be_hidden()
    portal.locator(".roc-chart-month").last.focus()
    expect(portal.locator(".roc-chart-tooltip")).to_contain_text("Pendiente")
    portal.keyboard.press("Escape")
    portal.get_by_role(
        "heading", name="Distribución del consumo", exact=True
    ).click()
    portal.mouse.move(0, 0)
    portal.evaluate("document.activeElement.blur()")
    portal.locator(".roc-chart-plot").evaluate("e => e.scrollLeft = 0")
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    assert (
        portal.locator(
            "#ops-health [style],#ops-capacity-details [style]"
        ).count()
        == 0
    )
    out = Path("tmp/roc-overview-design")
    out.mkdir(exist_ok=True)
    portal.locator("#ops-health").screenshot(
        path=str(out / f"overview-{width}.png")
    )
    portal.locator(".ops-capacity-section").screenshot(
        path=str(out / f"capacity-{width}.png")
    )
    portal.locator("#ops-metrics").screenshot(
        path=str(out / f"summary-{width}.png")
    )
    portal.get_by_role("combobox", name="Mes del resumen ROC").select_option(
        "2026-12"
    )
    expect(primary.locator('[data-metric="Burn"] .ops-value')).to_have_text(
        "Pendiente"
    )
    expect(primary.locator('[data-metric="ETC"] .ops-value')).to_have_text(
        "Pendiente"
    )
    assert not problems


@pytest.mark.parametrize("width", [1450, 390])
def test_eva4_summary_keeps_processes_and_flags_missing_balances(
    portal, loads, width
):
    problems = watch(portal)
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/operativa/eva-4/")
    kpis = portal.locator(".eva4-kpis")
    expect(kpis.locator(".eva4-kpi")).to_have_count(6)
    expect(kpis.locator(".kpi-database b")).to_have_text("0")
    expect(kpis.locator(".eva4-kpi").last.locator("b")).to_have_text("1")
    expect(kpis).not_to_contain_text("Costo · esfuerzo")
    info = kpis.get_by_role(
        "button", name="Información de sobre límite", exact=True
    )
    info.click()
    expect(kpis.get_by_role("tooltip")).to_contain_text(
        "Hours Balance negativo"
    )
    portal.keyboard.press("Escape")
    expect(kpis.get_by_role("tooltip")).to_be_hidden()
    expect(portal.locator("#eva4-processes tbody tr")).to_have_count(3)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    info.evaluate("e => e.blur()")
    portal.mouse.move(0, 0)
    kpis.screenshot(path=f"tmp/roc-overview-design/eva4-summary-{width}.png")
    assert not problems


def test_eva4_unknown_process_balance_is_pending(
    portal, roc_overview, monkeypatch
):
    from apps.portal.services import eva4

    report = eva4.load_eva4()
    for process in report["active_processes"]:
        process["hours_balance"] = None
    portal.goto(portal.base + "/operativa/eva-4/")
    card = portal.locator(".eva4-kpis .kpi-database")
    expect(card.locator("b")).to_have_text("Pendiente")
    expect(card).to_contain_text("Sin balance: 4")

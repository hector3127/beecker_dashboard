"""Project overview requested by Finance, without automatic reclassification."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_ixs_executive import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_hours_first_and_unclassified_excess_warning(
    portal, ixs, project_detail, width
):
    data, _ = project_detail
    data["presupuesto"].update(
        budget=100, burn=160, etc=-60, consumoDisponible=True
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    requests = []
    portal.on("request", lambda request: requests.append(request.url))
    portal.goto(portal.base + "/proyectos/AMK.008/")
    expect(portal.locator("#ixs-budget-hours .value")).to_have_text("100 h")
    expect(portal.locator("#ixs-consumed-hours .value")).to_have_text("160 h")
    expect(portal.locator("#ixs-hours-balance .value")).to_have_text("-60 h")
    expect(portal.locator("#ixs-consumed-cost")).to_have_count(0)
    expect(
        portal.get_by_text("Desviación del presupuesto", exact=True)
    ).to_have_count(0)
    expect(
        portal.get_by_role("heading", name="Finanzas del proyecto", exact=True)
    ).to_have_count(0)
    notice = portal.locator("#ixs-investment-alert")
    expect(notice).to_be_visible()
    expect(notice).to_contain_text("Horas excedidas por clasificar")
    assert not any(
        "/presupuesto-financiero/" in url or "/costo-consumido/" in url
        for url in requests
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    folder = Path("outputs/finance-review-20261201")
    folder.mkdir(parents=True, exist_ok=True)
    portal.locator(".ixs-exec-view > section").first.screenshot(
        path=str(folder / f"project-{width}.png")
    )


@pytest.mark.parametrize("can_review", [True, False])
def test_finance_review_form_and_direction_view(portal, can_review):
    from apps.portal.api.serializers import margins_screen
    from apps.portal.services.opportunity_profitability import (
        build_opportunities,
        opportunity_summary,
    )
    from tests.portal.test_opportunity_profitability import reader

    report = build_opportunities(
        reader(
            ["Collected", "Acme", "OP", "RaaS", "P1", 0, "2026-10-01", 100, 0.5]
        )
    )
    report.update(
        summary=opportunity_summary(report["opportunities"]),
        preparing=False,
        can_review=can_review,
    )
    response = margins_screen(report, "Acme")
    portal.route(
        "**/screens/margenes/**", lambda route: route.fulfill(json=response)
    )
    saved = []

    def review(route):
        if route.request.method == "POST":
            saved.append(route.request.post_data_json)
            route.fulfill(
                status=201, json={"data": {"status": "validated"}, "meta": {}}
            )
        else:
            route.fulfill(
                json={"data": {"history": [], "current": None}, "meta": {}}
            )

    portal.route("**/finance/reviews/**", review)
    portal.goto(portal.base + "/ejecutiva/oportunidades/?nombre=Acme")
    portal.get_by_role("button", name="Ver oportunidades", exact=True).click()
    portal.get_by_role("button", name="Ver IDs ligados (1)", exact=True).click()
    control = portal.locator(".finance-review")
    if not can_review:
        expect(control).to_have_count(0)
        return
    control.locator("summary").first.click()
    control.get_by_label("Estado de revisión").select_option("validated")
    note = "<script>window.financeInjected=true</script>"
    control.get_by_label("Nota de revisión").fill(note)
    control.get_by_role("button", name="Guardar revisión").click()
    expect(control.get_by_role("status")).to_contain_text(
        "Validado por Finanzas"
    )
    assert saved == [{"status": "validated", "note": note}]
    assert portal.evaluate("window.financeInjected") is None


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_aer_has_hours_instead_of_monetary_cost_card(
    portal, project_detail, width
):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + "/proyectos/AER.001/")
    overview = portal.locator(".aer-exec-top")
    expect(
        overview.locator(".label").get_by_text("Plan de horas", exact=True)
    ).to_be_visible()
    expect(
        overview.locator(".label").get_by_text("Registradas", exact=True)
    ).to_be_visible()
    expect(
        overview.locator(".label").get_by_text("Saldo", exact=True)
    ).to_be_visible()
    expect(overview.get_by_text("Costo real", exact=True)).to_have_count(0)
    expect(
        overview.get_by_text("Presupuesto consumido", exact=True)
    ).to_have_count(0)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    overview.screenshot(path=f"outputs/finance-review-20261201/aer-{width}.png")

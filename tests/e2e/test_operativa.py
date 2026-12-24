"""Operativa en un navegador real: estructura, filtros, bloques y alcance."""

import re

import pytest
from playwright.sync_api import expect

from apps.access.scope import AccessScope
from apps.portal import views
from apps.portal.schemas import MonthFacturability
from apps.portal.services.operations_summary import build_operations_summary
from tests.access.fake_provider import DictProvider
from tests.e2e.conftest import watch

pytestmark = pytest.mark.django_db(transaction=True)

PAGE = "/operativa/"
SLOW = 20000


def test_roc_summary_uses_eva4(portal, datos, billing):
    portal.goto(portal.base + PAGE + "?servicio=ROC")
    expect(portal.locator("#ops-service")).to_have_value("ROC")
    expect(portal.locator(".ops-roc-metrics .ops-metric")).to_have_count(6)
    expect(portal.locator("#ops-metrics")).to_contain_text("Procesos activos")
    expect(portal.locator("#ops-metrics")).to_contain_text("FTE ROC")
    expect(portal.locator("#ops-metrics")).not_to_contain_text(
        "Capacidad disponible"
    )
    expect(portal.locator("#ops-health")).to_contain_text(
        "Consumo de soporte por servicio"
    )
    expect(portal.locator("#ops-health")).to_contain_text(
        "Servicios y renovaciones"
    )
    expect(portal.locator("#ops-managers")).to_be_hidden()


@pytest.mark.parametrize("width", [1450, 390])
def test_roc_service_budget_and_monthly_chart(portal, datos, width):
    from pathlib import Path

    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE + "?servicio=ROC")
    comparison = portal.locator(".roc-consumption-comparison")
    expect(comparison).to_be_visible()
    expect(portal.locator("#ops-refresh-status")).not_to_contain_text(
        re.compile("Calculando|Actualizando|Proyectos y estados"), timeout=SLOW
    )
    expect(comparison.locator("thead")).to_contain_text("Consumo (%)")
    expect(comparison.locator("thead")).to_be_visible()
    expect(comparison.locator("tbody tr")).to_have_count(4)
    expect(comparison.locator("tbody")).to_contain_text("AER ROC")
    expect(comparison.locator(".roc-chart-plot > svg")).to_be_visible()
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    output = Path("tmp/design/roc-comparison")
    output.mkdir(parents=True, exist_ok=True)
    comparison.screenshot(path=str(output / f"comparison-{width}.png"))


def month(key, label, percent, fixed=None, variable=None):
    return MonthFacturability(
        month=key,
        label=label,
        short_label=label[:3],
        person_hours=0,
        capacity=0,
        fixed_hours=0,
        fixed_percent=fixed,
        fixed_hc=0,
        variable_capacity=0,
        variable_hours=0,
        variable_percent=variable,
        variable_hc=0,
        service_hours=(),
        free_hours=0,
        free_fte=0,
        global_percent=percent,
    )


@pytest.fixture
def billing(monkeypatch):
    """Tres meses de facturabilidad; el ultimo es el destacado."""
    summary = build_operations_summary(
        [
            month("2026-07", "Julio 2026", 66.0, 10.0, 56.0),
            month("2026-08", "Agosto 2026", 74.5, 12.0, 62.5),
            month("2026-09", "Septiembre 2026", 68.5, 11.0, 57.5),
        ],
        month_closed=True,
    )
    monkeypatch.setattr(
        views,
        "operations_summary_data",
        lambda refresh=False, team=None: summary,
    )


def ready(portal):
    """Espera a que terminen todos los bloques de la actualizacion."""
    expect(portal.locator("#ops-metric-progress .ops-value")).to_have_text(
        re.compile(r"\d+"), timeout=SLOW
    )
    expect(portal.locator("#ops-refresh-status")).not_to_contain_text(
        re.compile("Calculando|Actualizando|Proyectos y estados"), timeout=SLOW
    )


def choose_filter(portal, control, name):
    """Usa el selector desplegable visible de Operativa."""
    picker = portal.locator(f"label:has(#{control}) + details")
    picker.locator("summary").click()
    picker.get_by_role("button", name=name, exact=True).click()


def test_structure_has_the_sections_in_order_and_one_main(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    assert portal.locator("main").count() == 1
    assert portal.locator("h1").inner_text() == "Operativa"
    titles = portal.eval_on_selector_all(
        "main h2", "els => els.map(e => e.textContent)"
    )
    assert titles == [
        "Resumen",
        "Avance del portafolio",
        "Delivery manager",
        "EVA",
        "Facturabilidad",
        "Capacidad del equipo",
    ]
    assert portal.locator(".ops-primary-metrics .ops-metric").count() == 6
    assert portal.locator(".ops-investment-summary .ops-metric").count() == 2
    expect(portal.locator("label:has(#ops-service) + details")).to_be_visible()
    expect(portal.get_by_role("link", name="Todas las cuentas")).to_be_visible()


def test_first_paint_shows_the_saved_cut_then_refreshes_by_blocks(
    portal, datos
):
    def slow(route):
        portal.wait_for_timeout(600)  # el estado intermedio dura lo suficiente
        route.continue_()

    portal.route("**/api/v1/screens/operativa/datos/**", slow)
    portal.goto(portal.base + PAGE)

    # Sin corte guardado: hay cifras de proyectos pero no de consumo.
    expect(portal.locator("#ops-metric-progress")).to_contain_text("3")
    expect(portal.locator("#ops-refresh-status")).to_contain_text(
        re.compile("Calculando|Actualizando|Proyectos y estados")
    )
    ready(portal)
    expect(portal.locator("#ops-metric-budget")).to_contain_text("Budget")
    expect(portal.locator("#ops-refresh-status")).to_contain_text(
        re.compile("Consulta completada|Actualización parcial")
    )
    expect(portal.locator("#portal-freshness-text")).to_contain_text("Datos al")


@pytest.mark.parametrize("width", [1450, 390])
def test_initial_sections_show_loading_icons_until_snapshot_arrives(
    portal, datos, billing, width
):
    from pathlib import Path

    waiting = []
    pattern = re.compile(r".*/api/v1/screens/operativa/(\?.*)?$")
    portal.route(pattern, lambda route: waiting.append(route))
    portal.set_viewport_size({"width": width, "height": 1100})
    portal.emulate_media(reduced_motion="reduce")
    portal.goto(portal.base + PAGE)
    expect(
        portal.locator(".ops-section-loading .metric-spinner")
    ).to_have_count(7)
    for selector in [
        "#ops-metrics",
        "#ops-health",
        "#ops-managers",
        "#ops-eva-cards",
        "#facturability-summary",
        "#ops-capacity",
    ]:
        expect(portal.locator(selector)).to_have_attribute("aria-busy", "true")
        expect(portal.locator(selector + " .metric-spinner")).to_be_visible()
    assert (
        portal.locator(".metric-spinner").first.evaluate(
            "e => getComputedStyle(e).animationName"
        )
        == "none"
    )
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    output = Path("tmp/design/operativa-loading")
    output.mkdir(parents=True, exist_ok=True)
    portal.screenshot(path=str(output / f"initial-{width}.png"), full_page=True)
    portal.unroute(pattern)
    for route in waiting:
        route.continue_()
    ready(portal)
    expect(portal.locator(".ops-section-loading")).to_have_count(0)


def test_capacity_month_shows_loading_icon_while_query_is_pending(
    portal, datos, billing
):
    portal.goto(portal.base + PAGE)
    ready(portal)
    waiting = []
    pattern = re.compile(r".*/api/v1/screens/operativa/datos/.*mes=2026-10.*")
    portal.route(pattern, lambda route: waiting.append(route))
    month = portal.locator("#ops-capacity-select")
    month.fill("2026-10")
    month.dispatch_event("change")
    expect(portal.locator("#ops-capacity .metric-spinner")).to_be_visible()
    expect(
        portal.locator("#ops-capacity-details .metric-spinner")
    ).to_be_visible()
    expect(portal.locator("#ops-capacity")).to_have_attribute(
        "aria-busy", "true"
    )
    portal.unroute(pattern)
    for route in waiting:
        route.continue_()
    expect(portal.locator("#ops-capacity .ops-section-loading")).to_have_count(
        0
    )
    expect(portal.locator("#ops-capacity")).to_have_attribute(
        "aria-busy", "false"
    )


def test_service_filter_updates_indicators_url_and_history(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)
    service = portal.get_by_label("Filtrar portafolio por servicio")
    assert "T&M" in service.locator("option").all_inner_texts()

    choose_filter(portal, "ops-service", "T&M")
    ready(portal)

    assert "servicio=T%26M" in portal.url
    expect(service).to_have_value("T&M")
    expect(portal.locator("#ops-metric-progress")).to_contain_text("1")
    expect(portal.locator("#ops-managers")).not_to_contain_text("Laura Vega")
    expect(portal.locator("#ops-investment-operational")).to_have_count(0)
    expect(portal.locator("#ops-metric-fte")).to_contain_text("FTE")

    portal.go_back()
    ready(portal)
    assert "servicio" not in portal.url
    expect(service).to_have_value("")
    expect(portal.locator("#ops-metric-progress")).to_contain_text("3")
    expect(portal.locator("#ops-managers")).to_contain_text("Laura Vega")


def test_filter_from_the_url_is_applied_on_load(portal, datos):
    portal.goto(f"{portal.base}{PAGE}?servicio=T%26M")
    ready(portal)

    expect(
        portal.get_by_label("Filtrar portafolio por servicio")
    ).to_have_value("T&M")
    expect(portal.locator("#ops-metric-progress")).to_contain_text("1")


def test_a_filter_with_no_projects_says_so(portal, datos):
    portal.goto(f"{portal.base}{PAGE}?servicio=IXB")
    ready(portal)

    expect(portal.locator("#ops-managers .vacio")).to_have_text(
        "Ningún proyecto coincide con los filtros."
    )


def test_account_entry_opens_all_accounts_and_returns(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    portal.get_by_role("link", name="Todas las cuentas").click()
    portal.wait_for_url(re.compile(r"/ejecutiva/cuentas/"))
    portal.get_by_role("link", name="Regresar a Operativa").click()
    portal.wait_for_url(re.compile(r"/operativa/$"))


def test_automatic_refresh_loads_blocks_without_manual_controls(portal, datos):
    requested = []
    portal.on(
        "request",
        lambda r: requested.append(r.url),
    )
    portal.goto(portal.base + PAGE)
    ready(portal)

    blocks = {
        re.search(r"bloque=(\w+)", u).group(1)
        for u in requested
        if "bloque=" in u
    }
    assert blocks == {"eva3", "inversion", "capacidad", "eva4"}
    assert any("facturabilidad" in u for u in requested)
    expect(portal.locator("#ops-refresh-button")).to_have_count(0)


def test_a_block_that_fails_keeps_what_is_shown_and_is_named(portal, datos):
    portal.route(
        re.compile(r".*/screens/operativa/datos/.*bloque=eva3.*"),
        lambda route: route.fulfill(status=502, body="<html>"),
    )

    portal.goto(portal.base + PAGE)
    ready(portal)

    status = portal.locator("#ops-refresh-status")
    expect(status).to_contain_text("Actualización parcial")
    expect(status).to_contain_text("EVA 3")
    expect(portal.locator("#ops-metric-progress")).to_contain_text("3")  # sigue


def test_snapshot_failure_offers_a_retry(portal, datos):
    portal.route(
        re.compile(r".*/screens/operativa/(\?.*)?$"),
        lambda route: route.fulfill(status=502, body="<html>"),
    )
    portal.goto(portal.base + PAGE)

    alert = portal.get_by_role("alert")
    expect(alert).to_contain_text("El servidor no pudo completar la consulta")
    expect(portal.locator(".ops-section-loading")).to_have_count(0)
    expect(portal.locator("#ops-metrics")).to_have_attribute(
        "aria-busy", "false"
    )

    portal.unroute(re.compile(r".*/screens/operativa/(\?.*)?$"))
    alert.get_by_role("button", name="Reintentar").click()
    ready(portal)
    expect(portal.locator("#ops-metric-progress")).to_contain_text("3")


def test_portfolio_card_shows_progress_and_renewals(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    card = portal.locator("#ops-health")
    expect(
        card.get_by_role("heading", name="Avance del portafolio")
    ).to_be_visible()
    expect(card.locator(".ops-portfolio-advance progress")).to_be_visible()
    expect(
        card.get_by_role("heading", name="Próximos a renovar")
    ).to_be_visible()
    expect(card.locator(".ops-health-figure")).to_have_count(0)


def test_manager_cards_link_to_their_detail_and_the_carousel_scrolls(
    portal, datos
):
    portal.goto(portal.base + PAGE)
    ready(portal)

    link = portal.locator("#ops-managers").get_by_role("link", name="Alberto")
    assert link.get_attribute("href") == (
        "/operativa/delivery-manager/alberto/?nombre=Alberto"
    )
    track = portal.locator(".dm-track")
    portal.set_viewport_size({"width": 600, "height": 900})
    portal.get_by_role(
        "button", name="Ver siguientes Delivery Managers"
    ).click()
    portal.wait_for_timeout(600)
    assert track.evaluate("e => e.scrollLeft") > 0


def test_capacity_and_eva_cards_show_their_numbers(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    capacity = portal.locator("#ops-capacity")
    expect(capacity).to_contain_text("96")
    expect(capacity).to_contain_text("horas disponibles")
    expect(capacity).to_contain_text(
        "Capacidad base del mes: 160 h (suma de horas disponibles por persona)"
    )
    expect(capacity).to_contain_text("1 personas sobre jornada")
    meter = capacity.locator(".ops-meter i")
    assert meter.evaluate("e => e.style.width") == "40%"
    eva4 = portal.locator("#ops-eva4-card")
    expect(eva4).to_contain_text("Activos")
    expect(portal.locator("#ops-eva-cards")).to_contain_text("EVA 1")
    expect(portal.locator("#ops-eva-cards")).to_contain_text("EVA 3")


def test_billing_shows_the_latest_month_and_a_bar_changes_it(
    portal, datos, billing
):
    portal.goto(portal.base + PAGE)
    ready(portal)

    summary = portal.locator("#facturability-summary")
    expect(summary.locator(".billing-value")).to_have_text("68.5%")
    expect(summary.locator(".billing-gap")).to_have_text(
        "↓ 1.5 puntos abajo de la meta"
    )
    expect(summary.locator(".billing-label")).to_have_text(
        "Septiembre 2026 · último mes cerrado"
    )
    assert summary.locator(".billing-bar").count() == 3

    summary.get_by_role("button", name=re.compile("Agosto 2026")).click()

    expect(summary.locator(".billing-value")).to_have_text("74.5%")
    expect(summary.locator(".billing-gap")).to_have_text(
        "↑ 4.5 puntos arriba de la meta"
    )
    expect(summary.locator(".billing-label")).to_have_text(
        "Agosto 2026 · mes seleccionado"
    )
    expect(
        summary.get_by_role("button", name=re.compile("Agosto 2026"))
    ).to_have_attribute("aria-pressed", "true")
    # Con teclado tambien.
    bar = summary.get_by_role("button", name=re.compile("Julio 2026"))
    bar.focus()
    portal.keyboard.press("Enter")
    expect(summary.locator(".billing-value")).to_have_text("66%")


def test_billing_failure_is_explained_and_does_not_block_the_rest(
    portal, datos, monkeypatch
):
    def broken(refresh=False):
        raise RuntimeError("sin fuentes")

    monkeypatch.setattr(views, "operations_summary_data", broken)
    portal.goto(portal.base + PAGE)
    ready(portal)

    expect(portal.locator("#facturability-summary")).to_contain_text(
        "No se pudo cargar facturabilidad"
    )
    expect(portal.locator("#ops-metric-progress")).to_contain_text("3")
    expect(portal.locator("#ops-refresh-status")).to_contain_text(
        "no se pudo actualizar facturabilidad"
    )


def test_source_errors_are_reported_with_the_cut_still_visible(
    portal, datos, monkeypatch
):
    from tests.portal.test_views import portfolio, stub_portfolio

    stub_portfolio(monkeypatch, portfolio(), error="Azure no responde.")
    portal.goto(portal.base + PAGE)
    ready(portal)

    expect(portal.locator("#ops-alerts")).to_contain_text("Azure no responde.")


def test_capture_button_is_absent(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    expect(
        portal.get_by_role("button", name="Descargar captura")
    ).to_have_count(0)


def test_page_has_no_errors_or_csp_violations(portal, datos, billing, settings):
    settings.CSP_REPORT_ONLY = True
    problems = watch(portal)

    portal.goto(portal.base + PAGE)
    ready(portal)
    choose_filter(portal, "ops-service", "T&M")
    ready(portal)

    assert problems == []


def test_limited_scope_hides_team_figures_and_other_accounts(
    portal, datos, settings, client, django_user_model
):
    settings.ACCESS_ENFORCED = True
    settings.ACCESS_PROVIDER = "tests.access.fake_provider.DictProvider"
    DictProvider.GRANTS = {
        "ana": (
            frozenset({"view_operations"}),
            AccessScope.limited(accounts=["ACME"]),
        )
    }
    client.force_login(django_user_model.objects.create_user("ana"))
    portal.context.add_cookies(
        [
            {
                "name": "sessionid",
                "value": client.cookies["sessionid"].value,
                "url": portal.base,
            }
        ]
    )
    try:
        portal.goto(portal.base + PAGE)
        ready(portal)

        expect(portal.locator("#ops-metric-progress")).to_contain_text("2")
        body = portal.locator("body")
        expect(body).not_to_contain_text("Clinica Sur")
        assert (
            "Clinica Sur"
            not in portal.get_by_label("Abrir detalle de cuenta").inner_text()
        )
        expect(portal.locator("#ops-capacity")).to_contain_text(
            "no disponibles con tu acceso"
        )
        expect(portal.locator("#facturability-summary")).to_contain_text(
            "no disponibles con tu acceso"
        )
        expect(portal.locator("#ops-eva-cards")).to_contain_text(
            "no disponibles con tu acceso"
        )
    finally:
        DictProvider.GRANTS = {}


def test_a_person_without_the_capability_cannot_open_the_page(
    portal, settings, client, django_user_model
):
    settings.ACCESS_ENFORCED = True
    settings.ACCESS_PROVIDER = "tests.access.fake_provider.DictProvider"
    DictProvider.GRANTS = {
        "sin": (frozenset({"view_executive"}), AccessScope.everything())
    }
    client.force_login(django_user_model.objects.create_user("sin"))
    portal.context.add_cookies(
        [
            {
                "name": "sessionid",
                "value": client.cookies["sessionid"].value,
                "url": portal.base,
            }
        ]
    )
    try:
        response = portal.goto(portal.base + PAGE)
        assert response.status == 403
    finally:
        DictProvider.GRANTS = {}


def hrefs(portal, selector):
    return portal.eval_on_selector_all(
        selector, "els => els.map(e => e.getAttribute('href'))"
    )


def test_navigation_and_detail_links(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    assert hrefs(portal, ".nav a") == ["/", "/operativa/", "/comercial/"]
    eva = hrefs(portal, "#ops-eva-cards a")
    assert {
        "/operativa/eva-1/",
        "/operativa/eva-3/",
        "/operativa/eva-4/",
    } <= set(eva)
    assert "/operativa/eva-2/" not in eva
    buttons = hrefs(portal, "a.ops-button")
    from urllib.parse import urlsplit

    capacity = [
        urlsplit(h)
        for h in buttons
        if urlsplit(h).path == "/capacidad-instalada/"
    ]
    assert len(capacity) == 1
    assert "mes=" in capacity[0].query
    assert "/operativa/facturabilidad/" in buttons
    assert "/operativa/facturabilidad/especialidad/" in buttons
    assert "/operativa/facturabilidad/recurso/" in buttons
    assert "/operativa/kpis-delivery-managers/" in buttons
    expect(portal.locator(".dm-investment-link")).to_have_count(0)
    assert all(h != "/legacy/" for h in hrefs(portal, "a"))


def test_eva_cards_show_real_numbers(portal, datos):
    portal.goto(portal.base + PAGE)
    ready(portal)

    eva1 = portal.locator("#ops-eva-cards .eva-card").nth(0)
    expect(eva1).to_contain_text("EVA 1")
    stats = eva1.locator(".eva-value").all_inner_texts()
    assert stats == ["4", "4 d", "50%"]
    eva3 = portal.locator("#ops-eva-cards .eva-card").nth(1)
    assert eva3.locator(".eva-value").all_inner_texts() == ["0", "—", "—"]


def test_empty_portfolio_says_so(portal, datos, monkeypatch):
    from tests.portal.test_views import stub_portfolio

    stub_portfolio(monkeypatch)
    portal.goto(portal.base + PAGE)
    ready(portal)

    expect(portal.locator("#ops-managers .vacio")).to_have_text(
        "Sin proyectos que mostrar todavía."
    )
    expect(portal.locator("#ops-metric-progress")).to_contain_text("0")


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_reference_design_and_header_filters(portal, datos, billing, width):
    from pathlib import Path

    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    ready(portal)
    expect(portal.locator("label:has(#ops-service) + details")).to_be_visible()
    expect(portal.get_by_role("link", name="Todas las cuentas")).to_be_visible()
    controls = portal.locator(
        ".ops-filters details, .ops-profitability-link"
    ).evaluate_all("items => items.map(e => e.getBoundingClientRect().top)")
    assert abs(controls[0] - controls[1]) < 2

    expect(
        portal.locator(".ops-summary-tools #ops-refresh-button")
    ).to_have_count(0)
    expect(portal.locator("#ops-health .ops-portfolio-advance")).to_be_visible()
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    target = Path("tmp/design/operativa-reference")
    target.mkdir(parents=True, exist_ok=True)
    portal.screenshot(
        path=str(target / f"operativa-{width}.png"), full_page=True
    )


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_billing_reference_range_and_target(portal, datos, monkeypatch, width):
    from pathlib import Path

    summary = build_operations_summary(
        [
            month(
                f"2026-{i:02d}",
                [
                    "Enero",
                    "Febrero",
                    "Marzo",
                    "Abril",
                    "Mayo",
                    "Junio",
                    "Julio",
                    "Agosto",
                    "Septiembre",
                ][i - 1]
                + " 2026",
                60 + i * 2,
                12,
                48 + i * 2,
            )
            for i in range(1, 10)
        ],
        month_closed=True,
    )
    monkeypatch.setattr(
        views, "operations_summary_data", lambda refresh=False: summary
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    ready(portal)
    panel = portal.locator(".ops-billing-section")
    expect(panel.locator(".billing-bar")).to_have_count(9)
    expect(panel.locator(".billing-target-line")).to_have_attribute(
        "data-target", "70"
    )
    expect(panel.locator(".billing-value")).to_have_text("78%")
    picker = portal.get_by_label("Meses de facturabilidad")
    picker.select_option("3")
    expect(panel.locator(".billing-bar")).to_have_count(3)
    panel.locator(".billing-bar").first.click()
    expect(panel.locator(".billing-value")).to_have_text("74%")
    picker.select_option("6")
    expect(panel.locator(".billing-bar")).to_have_count(6)
    expect(panel.locator(".billing-value")).to_have_text("74%")
    picker.select_option("all")
    expect(panel.locator(".billing-bar")).to_have_count(9)
    bar = panel.locator(".billing-bar").first
    bar.focus()
    portal.keyboard.press("Enter")
    expect(panel.locator(".billing-value")).to_have_text("62%")
    expect(panel.locator(".billing-gap")).to_have_text(
        "↓ 8 puntos abajo de la meta"
    )
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    target = Path("tmp/design/billing-reference")
    target.mkdir(parents=True, exist_ok=True)
    if width == 390:
        assert (
            panel.locator(".ops-billing-heading-text").bounding_box()["width"]
            > 240
        )
    panel.get_by_role("heading", name="Facturabilidad", exact=True).click()
    panel.screenshot(path=str(target / f"billing-{width}.png"))


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_eva_reference_cards_keep_source_values(portal, datos, width):
    from pathlib import Path

    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    ready(portal)
    panel = portal.locator("#ops-evas")
    expect(panel.locator(".eva-card")).to_have_count(3)
    expect(
        panel.locator("progress, .eva-progress-block, .eva-roc-note")
    ).to_have_count(0)
    expect(panel.locator(".eva-tone-blue progress")).to_have_count(0)
    expect(panel.locator("#ops-eva4-card progress")).to_have_count(0)
    expect(panel).not_to_contain_text("vs. mes anterior")
    assert panel.locator(".eva-tone-violet .eva-value").all_inner_texts() == [
        "4",
        "4 d",
        "50%",
    ]
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    target = Path("tmp/design/eva-cards-reference")
    target.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(target / f"evas-{width}.png"))


def test_selected_billing_month_uses_rounded_highlight(portal, datos, billing):
    from pathlib import Path

    portal.goto(portal.base + PAGE)
    ready(portal)
    panel = portal.locator(".ops-billing-section")
    bar = panel.get_by_role("button", name=re.compile("Agosto 2026"))
    bar.click()
    expect(bar).to_have_attribute("aria-pressed", "true")
    expect(panel.locator(".billing-value")).to_have_text("74.5%")
    assert bar.locator(".billing-selection-bg").get_attribute("rx") == "12"
    assert bar.evaluate("node=>getComputedStyle(node).outlineStyle") == "none"
    assert (
        bar.locator(".billing-selected-bar")
        .get_attribute("fill")
        .startswith("url(#billing-selected-")
    )
    bar.focus()
    portal.keyboard.press("Enter")
    expect(panel.locator(".billing-value")).to_have_text("74.5%")
    panel.get_by_role("heading", name="Facturabilidad", exact=True).click()
    target = Path("tmp/design/billing-selection")
    target.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(target / "selected-month.png"))


@pytest.mark.parametrize("width", [1450, 900, 390])
def test_capacity_reference_keeps_hours_and_meter(portal, datos, width):
    from pathlib import Path

    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    ready(portal)
    panel = portal.locator(".ops-capacity-section")
    expect(panel.locator(".capacity-main-value")).to_have_text("96")
    expect(panel.locator(".capacity-meter-value strong")).to_have_text("40%")
    expect(panel.locator(".capacity-stat-billable strong")).to_have_text("64 h")
    expect(panel.locator(".capacity-stat-available strong")).to_have_text(
        "96 h"
    )
    expect(panel.locator(".capacity-stat-estimated strong")).to_have_text(
        "64 h"
    )
    expect(panel.locator(".capacity-detail-row")).to_have_count(3)
    expect(panel).not_to_contain_text("mes anterior")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    target = Path("tmp/design/capacity-reference")
    target.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(target / f"capacity-{width}.png"))


def test_investment_cards_identify_accumulated_active_project_scope(
    portal, datos
):
    portal.goto(portal.base + PAGE)
    ready(portal)
    operational = portal.locator("#ops-investment-operational")
    commercial = portal.locator("#ops-investment-commercial")
    expect(operational).to_contain_text("Inversión operativa acumulada")
    expect(commercial).to_contain_text("Inversión comercial acumulada")
    expect(operational).to_contain_text("INV_OPERATIVA")
    expect(commercial).to_contain_text("INV_COMERCIAL")
    expect(operational.locator(".ops-value")).to_have_text(
        re.compile(r"[\d,—]+ h|—")
    )
    expect(commercial.locator(".ops-value")).to_have_text(
        re.compile(r"[\d,—]+ h|—")
    )

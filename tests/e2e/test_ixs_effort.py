"""Esfuerzo IXS: paridad del contenido, modales, filtros y exportación."""

import copy
import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_project_detail_entry import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)
PAGE = "/proyectos/AMK.008/"


@pytest.mark.parametrize("width", [1450, 390])
def test_workforce_reference_is_visible_searchable_and_safe(
    portal, effort, fixed_day, width
):
    data, _, _ = effort
    data["filasRecursosCompleto"][0]["planilla"] = {
        "reason": "", "job": "Senior Development Lead <b>RH</b>",
        "band": "B3", "kind": "current", "date": "2026-12-15",
        "source": "Planilla Máster",
    }
    portal.set_viewport_size({"width": width, "height": 950})
    open_effort(portal)
    search = portal.get_by_label("Buscar persona o rol", exact=True)
    search.fill("Senior Development Lead")
    table = portal.locator(".ixs-effort-resource-table")
    expect(table.locator("tbody tr")).to_have_count(1)
    reference = table.locator(".ixs-workforce-reference")
    expect(reference.locator(".ixs-workforce-job")).to_have_text(
        "Senior Development Lead <b>RH</b>"
    )
    expect(reference.locator(".ixs-workforce-job b")).to_have_count(0)
    expect(reference).to_contain_text("Banda B3")
    expect(reference).to_contain_text("Planilla Máster · Referencia actual")
    search.fill("B3")
    expect(table.locator("tbody tr")).to_have_count(1)
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    Path("outputs/planilla-etapa2-20261215").mkdir(parents=True, exist_ok=True)
    table.scroll_into_view_if_needed()
    portal.screenshot(
        path=f"outputs/planilla-etapa2-20261215/{width}.png", full_page=True
    )


@pytest.mark.parametrize("width", [1450, 1000, 390])
def test_resource_table_headers_stay_above_rows_on_both_scroll_axes(
    portal, effort, fixed_day, width
):
    data, _, _ = effort
    template = copy.deepcopy(data["filasRecursosCompleto"][0])
    data["filasRecursosCompleto"] = [
        {**template, "nombre": f"Persona {index}"} for index in range(40)
    ]
    portal.set_viewport_size({"width": width, "height": 950})
    open_effort(portal)
    scroll = portal.locator(".ixs-effort-compact")
    scroll.scroll_into_view_if_needed()
    for bottom in (False, True):
        scroll.evaluate("""(node, bottom) => {
          node.scrollTop = bottom ? node.scrollHeight : 220;
          node.scrollLeft = bottom ? node.scrollWidth : 100;
        }""", bottom)
        portal.evaluate("() => new Promise(requestAnimationFrame)")
        result = scroll.evaluate("""node => {
          const box = node.getBoundingClientRect();
          const heads = [...node.querySelectorAll('thead th')];
          const frozen = heads[1].getBoundingClientRect();
          return heads.map((th, index) => {
            const r = th.getBoundingClientRect();
            const left = Math.max(r.left, box.left + 1,
              index > 1 ? frozen.right : box.left + 1);
            const right = Math.min(r.right,
              box.left + node.clientLeft + node.clientWidth);
            const visible = right - left > 4;
            const top = Math.max(r.top, box.top + 1);
            const hit = visible ? document.elementFromPoint(
              (left + right) / 2, top + Math.min(r.height / 2, 8)
            ) : null;
            return {text:th.textContent, delta:r.top-box.top,
              uncovered:!visible || hit?.closest('th') === th};
          });
        }""")
        assert all(abs(item["delta"] - 1) < 2 for item in result), result
        # Horizontally frozen names can cover the scrolling # column.
        assert all(item["uncovered"] for item in result[1:]), result
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    Path("outputs/effort-scroll-20261215").mkdir(parents=True, exist_ok=True)
    portal.screenshot(
        path=f"outputs/effort-scroll-20261215/{width}.png", full_page=True
    )


def test_pending_allocation_preserves_consumption_and_azure_role(
    portal, effort, fixed_day
):
    data, _, _ = effort
    for row in data["filasRecursosCompleto"]:
        row["asignacionPendiente"] = True
        row["horasEstimadas"] = 0
    data["filasRecursosCompleto"][0]["posicion"] = "Arquitecto"
    data["totalesRecursos"]["asignacionPendiente"] = True
    open_effort(portal)
    expect(portal.locator(".effort-allocation-note")).to_contain_text("Pendiente")
    first = portal.locator(".ixs-effort-resource-table tbody tr").first
    expect(first.locator("td").nth(2)).to_have_text("ARQ")
    expect(first.locator("td").nth(3)).to_have_text("Pendiente")
    expect(first.locator("td").nth(6)).to_have_text("Pendiente")
    expect(first.locator(".ixs-balance-badge")).to_have_count(0)


@pytest.fixture
def effort(portal, ixs, monkeypatch):
    from apps.portal.api import project_detail as api

    records = [
        {
            "id": str(i),
            "fecha": f"2026-10-{i + 1:02}",
            "recurso": "Ana Pérez",
            "actividad": "Desarrollo",
            "descripcion": f"Trabajo {i}",
            "duracion": 8,
            "inicio": "09:00",
            "fin": "17:00",
            "billable": True,
            "fueraHorario": i == 19,
        }
        for i in range(20)
    ]
    records += [
        {
            "id": "month" + str(i),
            "fecha": f"2026-{i:02}-01",
            "recurso": "Luis Gómez",
            "actividad": "Pruebas",
            "descripcion": "Validación",
            "duracion": 2.5,
            "inicio": "10:00",
            "fin": "12:30",
            "billable": False,
        }
        for i in range(5, 10)
    ]
    records += [
        {
            "id": "external",
            "fecha": "2026-10-22",
            "recurso": "Externo",
            "actividad": "",
            "descripcion": "=Descripción",
            "duracion": 1,
            "billable": True,
        }
    ]
    result = {"ok": True, "registros": records}
    calls = []

    def load(project):
        calls.append(project)
        return copy.deepcopy(result)

    monkeypatch.setattr(api, "records_dashboard", load)

    def rpc(route):
        if route.request.url.rstrip("/").endswith(
            "/getRegistrosClockifyProyecto"
        ):
            route.fulfill(json={"ok": True, "result": result})
        else:
            route.fallback()

    portal.route("**/api/rpc/**", rpc)
    return ixs[0], result, calls


def open_effort(portal):
    portal.goto(portal.base + PAGE)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    expect(portal.locator(".ixs-effort-kpis6")).to_be_visible()
    portal.wait_for_load_state("networkidle")


def open_modal(portal, kind):
    if kind == "activity":
        portal.locator(".ixs-effort-activity summary").first.click()
        portal.locator(".ixs-effort-member").first.click()
    elif kind == "records":
        portal.get_by_role("button", name="Ver más (").click()
    elif kind == "excess":
        portal.get_by_role(
            "button", name="Ver horas fuera de las estimadas"
        ).click()
    portal.wait_for_load_state("networkidle")


def state(portal, selector):
    return portal.evaluate(
        """selector => [...document.querySelectorAll(selector)]
      .map(el=>{const r=el.getBoundingClientRect(),c=getComputedStyle(el);
        return {tag:el.tagName.toLowerCase(),
          box:['x','y','width','height'].map(k=>Math.round(r[k]*10)/10),
          css:['fontSize','fontWeight','lineHeight','color','backgroundColor',
            'backgroundImage','paddingTop','paddingBottom','marginTop',
            'marginBottom','display','gap'].map(k=>c[k]),
          text:el.textContent.replace(/\\s+/g,'')};})""",
        selector,
    )


def compare(portal, name, selector, modal=None):
    out = Path("tmp/migration/project_detail/ixs_effort") / name
    out.mkdir(parents=True, exist_ok=True)
    open_effort(portal, True)
    if modal:
        open_modal(portal, modal)
    portal.mouse.move(0, 0)  # un puntero sobre una fila cambia su fondo
    before = state(portal, selector)
    portal.screenshot(path=str(out / "previous.png"), full_page=True)
    open_effort(portal)
    if modal:
        open_modal(portal, modal)
    portal.mouse.move(0, 0)
    after = state(portal, selector)
    portal.screenshot(path=str(out / "current.png"), full_page=True)
    (out / "differences.json").write_text(
        json.dumps(
            {
                "previous_count": len(before),
                "current_count": len(after),
                "differences": [
                    {"index": i, "previous": a, "current": b}
                    for i, (a, b) in enumerate(zip(before, after, strict=False))
                    if a != b
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    assert after == before


def test_dates_cache_and_navigation(portal, effort, fixed_day):
    _, _, calls = effort
    requests = []
    portal.on("request", lambda r: requests.append(r.url))
    open_effort(portal)
    portal.locator("#ixs-clock-desde").fill("2026-05-01")
    portal.locator("#ixs-clock-hasta").fill("2026-10-23")
    portal.get_by_role("button", name="Aplicar", exact=True).click()
    expect(portal.locator(".ixs-effort-records tbody tr")).to_have_count(5)
    expect(portal.get_by_role("button", name="Ver más (26)")).to_be_visible()
    open_modal(portal, "records")
    expect(portal.locator("#ixs-clockify-modal tbody tr")).to_have_count(26)
    portal.locator("#ixs-clockify-modal").get_by_role(
        "button", name="✕ Cerrar"
    ).click()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Ejecutivo", exact=True
    ).click()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    expect(portal.locator("#ixs-clock-desde")).to_have_value("2026-05-01")
    assert calls == ["AMK.008"]
    assert not any("/api/rpc/" in url for url in requests)


def test_excess_filters_sort_pages_and_csv(portal, effort, fixed_day, tmp_path):
    open_effort(portal)
    open_modal(portal, "excess")
    first = portal.locator("#ixs-excess-records details").first
    expect(first.locator("tbody tr")).to_have_count(8)
    first.get_by_role("button", name="Página siguiente").click()
    expect(first.locator("footer")).to_contain_text("Mostrando 9–14 de 14")
    first.get_by_role("button", name="Inicio").click()
    expect(first.locator("th").nth(1)).to_have_attribute(
        "aria-sort", "ascending"
    )
    portal.locator("#ixs-excess-from").fill("2026-10-19")
    portal.locator("#ixs-excess-to").fill("2026-10-22")
    portal.get_by_role("button", name="Aplicar fechas").click()
    expect(first.locator("tbody tr")).to_have_count(2)
    with portal.expect_download() as download:
        portal.get_by_role("button", name="↓ Exportar CSV").click()
    path = tmp_path / "excess.csv"
    download.value.save_as(path)
    assert (
        download.value.suggested_filename
        == "AMK.008_horas_excedidas_2026-10-19_2026-10-22.csv"
    )
    assert b"'=Descripci" in path.read_bytes()


@pytest.mark.parametrize("transport", [False, True])
def test_records_errors_keep_other_sections(
    portal, effort, fixed_day, transport
):
    _, result, _ = effort
    if transport:
        portal.route(
            "**/screens/proyectos/AMK.008/registros/",
            lambda route: route.abort("failed"),
        )
    else:
        result.update({"ok": False, "error": "Clockify no disponible"})
    open_effort(portal)
    expect(portal.locator("#ixs-actividad-card .ixs-empty")).not_to_have_text(
        "Consultando Clockify…"
    )
    expect(portal.locator("#ixs-registros-card .ixs-empty")).to_be_visible()
    expect(portal.locator(".effort-record-totals")).to_contain_text("50 h")
    expect(portal.locator("#ixs-tasks-effort")).to_contain_text(
        "Inversión operativa"
    )


def test_invalid_dates_preserve_applied_range(portal, effort, fixed_day):
    messages = []

    def dismiss(dialog):
        messages.append(dialog.message)
        dialog.dismiss()

    portal.on("dialog", dismiss)
    open_effort(portal)
    portal.locator("#ixs-clock-desde").fill("2026-10-23")
    portal.locator("#ixs-clock-hasta").fill("2026-10-01")
    portal.get_by_role("button", name="Aplicar", exact=True).click()
    assert (
        messages[-1]
        == "Selecciona fechas válidas; Desde debe ser anterior o igual a Hasta."
    )
    expect(portal.get_by_role("button", name="Ver más (3)")).to_be_visible()
    open_modal(portal, "excess")
    portal.locator("#ixs-excess-from").fill("2026-10-23")
    portal.locator("#ixs-excess-to").fill("2026-10-01")
    portal.get_by_role("button", name="Aplicar fechas").click()
    assert (
        messages[-1]
        == "La fecha de inicio debe ser anterior o igual a la fecha de fin."
    )
    expect(portal.locator("#ixs-excess-records details")).to_have_count(2)


def test_safe_text_in_activities_and_dialogs(portal, effort, fixed_day):
    data, result, _ = effort
    text = '<img src=x onerror="window.effortInjected=true">'
    result["registros"][0].update(
        {"recurso": text, "actividad": text, "descripcion": text}
    )
    data["filasRecursosCompleto"][0]["nombre"] = text
    data["filasRecursosCompleto"][0]["horasEstimadas"] = 0
    open_effort(portal)
    activity = portal.locator(".ixs-effort-activity").filter(has_text=text)
    activity.locator("summary").click()
    activity.locator(".ixs-effort-member").click()
    expect(portal.locator("#ixs-actividad-modal")).to_contain_text(text)
    assert portal.locator("#ixs-actividad-modal img").count() == 0
    portal.locator("#ixs-actividad-modal button").press("Escape")
    expect(portal.locator("#ixs-actividad-modal")).to_have_count(0)
    open_modal(portal, "excess")
    expect(portal.locator("#ixs-excess-modal")).to_contain_text(text)
    assert (
        portal.locator("#ixs-excess-modal img, #ixs-tab-contenido img").count()
        == 0
    )
    assert portal.evaluate("window.effortInjected") is None


def test_late_records_are_cached_without_overwriting_other_tab(
    portal, effort, fixed_day
):
    _, result, _ = effort
    held = []
    portal.route(
        "**/screens/proyectos/AMK.008/registros/",
        lambda route: held.append(route),
    )
    portal.goto(portal.base + PAGE)
    with portal.expect_request("**/screens/proyectos/AMK.008/registros/"):
        portal.locator(".ixs-nav").get_by_role(
            "button", name="Esfuerzo", exact=True
        ).click()
    expect(portal.locator("#ixs-actividad-card")).to_contain_text(
        "Consultando Clockify…"
    )
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Ejecutivo", exact=True
    ).click()
    assert len(held) == 1
    held[0].fulfill(json={"data": result, "meta": {}})
    portal.wait_for_load_state("networkidle")
    expect(portal.locator("#ixs-tab-contenido")).to_have_attribute(
        "data-renderer", "modular"
    )
    assert portal.locator("#ixs-actividad-card").count() == 0
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    expect(portal.locator(".ixs-effort-activity")).to_have_count(3)
    assert len(held) == 1


def test_reference_effort_chart_uses_project_hours_and_mobile_contains_tables(
    portal, effort, fixed_day
):
    open_effort(portal)
    expect(portal.locator(".ixs-effort-overview,.ixs-effort-quick")).to_have_count(0)
    chart = portal.get_by_role(
        "img", name="Horas registradas por mes", exact=True
    )
    expect(chart).to_be_visible()
    expect(
        chart.locator("title").filter(has_text="2026-10: 161 h")
    ).to_have_count(1)
    portal.locator("#ixs-clock-desde").fill("2026-10-21")
    portal.locator("#ixs-clock-hasta").fill("2026-10-27")
    portal.get_by_role("button", name="Aplicar", exact=True).click()
    expect(
        chart.locator("title").filter(has_text="2026-10: 161 h")
    ).to_have_count(1)
    expect(portal.locator(".ixs-effort-resource-table th").first).to_have_text(
        "#"
    )
    portal.set_viewport_size({"width": 390, "height": 844})
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_effort_budget_resource_comparison_and_responsive_layout(
    portal, effort, fixed_day, width
):
    data, result, _ = effort
    description = (
        "Gestión de actividades y validación de cambios del proyecto "
        "AMK.004_CR con el equipo de trabajo y seguimiento de pendientes."
    )
    result["registros"][18]["descripcion"] = description
    data["suspensiones"] = [
        {"fechaInicio": "2026-07-15", "fechaFin": "2026-08-03"}
    ]
    portal.set_viewport_size({"width": width, "height": 1000})
    open_effort(portal)
    cards = portal.locator(".ixs-effort-kpis6 .ixs-kpi")
    expect(cards).to_have_count(3)
    expect(cards.nth(0)).to_contain_text("Presupuesto del proyecto")
    expect(cards.nth(0).locator(".value")).to_have_text("100 h")
    expect(cards.nth(1).locator(".value")).to_have_text("43 h")
    expect(cards.nth(2).locator(".value")).to_have_text("57 h")
    expect(portal.locator(".effort-record-totals")).to_contain_text("50 h")
    expect(portal.locator(".effort-record-totals")).to_contain_text("46 h")
    expect(portal.locator(".effort-record-totals")).to_contain_text("4 h")
    expect(portal.locator(".effort-allocation-note")).to_contain_text("80 h")
    table = portal.locator(".ixs-effort-resource-table")
    luis = table.locator("tbody tr").filter(has_text="Luis Gómez")
    expect(luis.locator("td").nth(3)).to_have_text("20")
    expect(luis.locator("td").nth(4)).to_have_text("13")
    expect(luis.locator("td").nth(5)).to_have_text("4")
    expect(luis.locator("td").nth(6)).to_have_text("8")
    expect(table.locator("thead")).not_to_contain_text("Estado")
    assert table.evaluate("""table => {
      const cell=table.querySelectorAll('thead th')[3];
      const header=cell.getBoundingClientRect();
      const total=table.querySelectorAll('tfoot td')[0].getBoundingClientRect();
      return Math.abs(header.right-total.right)<2;
    }""")
    expect(
        portal.get_by_role("heading", name="Horas por recurso")
    ).to_have_count(0)
    expect(portal.get_by_role("heading", name="Horas por rol")).to_have_count(0)
    expect(
        portal.get_by_role("heading", name="Lectura rápida")
    ).to_have_count(0)
    expect(portal.locator(".ixs-effort-view [style]")).to_have_count(0)
    records = portal.locator("#ixs-registros-card")
    expect(records.locator(".effort-record-count")).to_have_text("3 registros")
    expect(records.locator(".ixs-effort-more")).to_contain_text(
        "Mostrando 3 de 3 registros"
    )
    cell = records.locator("td.description").filter(has_text=description)
    expect(cell).to_be_attached()
    assert cell.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
    assert cell.evaluate(
        "node => getComputedStyle(node).whiteSpace === 'normal'"
    )
    expect(records.locator(".effort-record-alert")).to_contain_text(
        "Fuera de horario"
    )
    expect(portal.locator(".effort-hold-marker")).to_have_count(2)
    expect(portal.locator(".effort-unclassified")).to_contain_text(
        "Sin actividad asignada"
    )
    search = portal.get_by_label("Buscar persona o rol", exact=True)
    search.fill("luis")
    expect(table.locator("tbody tr")).to_have_count(1)
    expect(table.locator("tbody")).to_contain_text("Luis Gómez")
    search.fill("")
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    if width == 390:
        assert portal.locator(".ixs-effort-trend-scroll").evaluate(
            "node => node.scrollLeft>0"
        )
    Path("tmp/ixs-effort-refresh").mkdir(exist_ok=True)
    portal.screenshot(
        path=f"tmp/ixs-effort-refresh/{width}.png", full_page=True
    )
    help_icon = portal.get_by_label(
        "Información de Saldo del proyecto", exact=True
    )
    if width > 760:
        help_icon.hover()
    else:
        help_icon.click()
    expect(help_icon.locator("..").get_by_role("tooltip")).to_contain_text(
        "menos consumo facturable"
    )
    help_icon.press("Escape")
    expect(help_icon.locator("..").get_by_role("tooltip")).to_be_hidden()


def test_assignment_state_response_keeps_resource_search(
    portal, effort, fixed_day
):
    held = []
    portal.route(
        "**/screens/proyectos/AMK.008/recursos/",
        lambda route: held.append(route),
    )
    portal.goto(portal.base + PAGE)
    with portal.expect_request("**/screens/proyectos/AMK.008/recursos/"):
        portal.locator(".ixs-nav").get_by_role(
            "button", name="Esfuerzo", exact=True
        ).click()
    search = portal.get_by_label("Buscar persona o rol", exact=True)
    search.fill("Luis")
    held[0].fulfill(
        json={
            "data": {
                "ok": True,
                "filas": [{"nombre": "Luis Gómez", "activo": False}],
            },
            "meta": {},
        }
    )
    table = portal.locator(".ixs-effort-resource-table")
    expect(table.locator("tbody tr")).to_have_count(1)
    expect(table.locator("tbody")).to_contain_text("Luis Gómez")
    expect(table.locator("tbody")).to_contain_text("Sin asignación vigente")
    expect(table.locator(".ixs-exec-inactive")).to_have_count(0)
    expect(search).to_have_value("Luis")


@pytest.mark.parametrize("available", [True, False])
def test_effort_overrun_and_unavailable_consumption_are_distinct(
    portal, effort, fixed_day, available
):
    data, _, _ = effort
    data["presupuesto"].update(
        budget=61, burn=92.75, etc=-31.75, consumoDisponible=available
    )
    open_effort(portal)
    cards = portal.locator(".ixs-effort-kpis6 .ixs-kpi")
    expect(cards.nth(1).locator(".value")).to_have_text(
        "93 h" if available else "—"
    )
    expect(cards.nth(2).locator(".value")).to_have_text(
        "-32 h" if available else "—"
    )
    expect(cards.nth(2)).to_have_attribute(
        "data-tone", "red" if available else "violet"
    )
    expect(cards.locator("progress,.track")).to_have_count(0)

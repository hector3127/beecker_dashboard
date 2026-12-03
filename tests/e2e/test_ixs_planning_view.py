"""Planeación modular: modelos, presentación, carga y navegación."""

import copy
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_executive import ixs as ixs
from tests.e2e.test_ixs_planning_transport import open_planning
from tests.e2e.test_ixs_planning_transport import planning as planning
from tests.e2e.test_project_detail_entry import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)
PAGE = "/proyectos/AMK.008/"


def enter(portal):
    portal.goto(portal.base + PAGE)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()


def test_late_reads_do_not_replace_reentered_planning(
    portal, planning, fixed_day
):
    plan, azure, _, _ = planning
    portal.goto(portal.base + PAGE)
    portal.wait_for_load_state("networkidle")
    held = []

    def hold_first(route):
        if len(held) < 2:
            held.append(route)
        else:
            route.fallback()

    portal.route("**/screens/proyectos/AMK.008/planeacion/**", hold_first)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator("#ixs-tab-contenido")).to_contain_text(
        "Cargando planeación…"
    )
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Ejecutivo", exact=True
    ).click()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator("#ixs-plan-vacaciones")).to_contain_text("Ana Pérez")
    assert len(held) == 2
    for route in held:
        route.fulfill(
            json={
                "data": {
                    "ok": True,
                    "items": [],
                    "vacaciones": [],
                    "compromisos": [],
                },
                "meta": {},
            }
        )
    portal.wait_for_load_state("networkidle")
    expect(portal.locator("#ixs-plan-vacaciones")).to_contain_text("Ana Pérez")
    expect(portal.locator("#ixs-azure-table tbody tr")).to_have_count(2)


def test_buttons_and_work_item_events_keep_their_existing_actions(
    portal, planning, fixed_day, monkeypatch
):
    from apps.portal.api import project_detail as api

    open_planning(portal)
    calls = []

    def save(*args):
        calls.append(args)
        return {"ok": True}

    monkeypatch.setattr(api.daily, "save_work_item_progress", save)
    first = portal.locator("#wi-row-101")
    first.locator("td:nth-child(5) input").fill("60")
    first.locator("td:nth-child(5) input").dispatch_event("change")
    expect(portal.locator("#wi-avance-101")).to_contain_text("48%")
    assert calls[0] == (101, "devConstruido", 60)
    portal.get_by_role("button", name="Ver todas", exact=True).click()
    expect(portal.locator("#ixs-plan-vacaciones")).to_be_in_viewport()
    portal.get_by_role("button", name="Comunicados", exact=False).click()
    expect(portal.locator("#ixe-overlay")).to_have_count(1)
    portal.evaluate("ixsCerrarExtension()")
    portal.get_by_role(
        "button", name="Ver en Azure DevOps ↗", exact=True
    ).click()
    expect(portal.locator(".ixs-nav button.active")).to_have_text(
        "Azure DevOps"
    )


def test_timeline_click_opens_existing_milestone_editor(
    portal, planning, ixs, fixed_day
):
    data, _ = ixs
    data["hitosAdicionales"] = [
        {
            "tipo": "Demo",
            "indice": 7,
            "fecha": "2026-09-10",
            "observacion": "Validación con cliente",
        },
        {
            "tipo": "Pase a QA",
            "indice": 8,
            "fecha": "2026-09-09",
            "observacion": "Validación QA",
        },
    ]

    def types(route):
        route.fulfill(json={"ok": True, "result": ["Demo"]})

    portal.route("**/api/rpc/obtenerTiposHitosExistentes/", types)
    open_planning(portal)
    marker = portal.locator("#ixs-gantt-historico button.plan-marker.demo")
    expect(marker).to_have_text("🎥")
    expect(marker).to_have_attribute("data-phase", "Development")
    qa = portal.locator("#ixs-gantt-historico button.plan-marker.qa")
    expect(qa).to_have_text("🧪")
    expect(qa).to_have_attribute("data-phase", "Development")
    qa_box, demo_box = qa.bounding_box(), marker.bounding_box()
    assert qa_box["x"] + qa_box["width"] <= demo_box["x"]
    expect(
        portal.get_by_role("button", name="+ Agregar hito", exact=True)
    ).to_have_count(1)
    portal.locator("#ixs-gantt-historico").screenshot(
        path="tmp/ixs-planning-refresh/phase-milestones.png"
    )
    marker.click()
    expect(portal.locator("#modal-hito-overlay")).to_have_count(1)
    expect(portal.locator(".mh-fecha")).to_have_value("2026-09-10")
    expect(portal.locator(".mh-obs")).to_have_value("Validación con cliente")
    expect(portal.locator("#mh-filas-container > div")).to_have_attribute(
        "data-edit-indice", "7"
    )


def test_historical_response_updates_gantt_without_restoring_legacy_dom(
    portal, planning, ixs, fixed_day
):
    data, responses = ixs
    data["hitos"] = data["historialCompleto"] = []
    held = []
    portal.route(
        "**/screens/proyectos/AMK.008/etapas/", lambda route: held.append(route)
    )
    enter(portal)
    expect(portal.locator("#ixs-plan-vacaciones")).to_contain_text("Ana Pérez")
    expect(portal.locator(".plan-phase-bar.execution")).to_have_count(0)
    assert len(held) == 1
    held[0].fulfill(json={"data": responses["stages_dashboard"], "meta": {}})
    expect(portal.locator(".plan-phase-bar.execution").first).to_be_visible()
    expect(portal.locator("#ixs-tab-contenido")).to_have_attribute(
        "data-renderer", "modular-planning"
    )
    assert portal.locator("#ixs-gantt-historico [onclick]").count() == 0


def test_source_text_is_rendered_safely(portal, planning, fixed_day):
    plan, azure, _, _ = planning
    text = '<img src=x onerror="window.planningInjected=true">'
    plan["vacaciones"][0]["comentarios"] = text
    azure["items"][0]["titulo"] = text
    azure["items"][0]["iterationPath"] = text
    open_planning(portal)
    expect(portal.locator("#ixs-plan-vacaciones")).to_contain_text(text)
    expect(portal.locator("#ixs-azure-table")).to_contain_text(text)
    assert portal.locator("#ixs-tab-contenido img").count() == 0
    assert portal.evaluate("window.planningInjected") is None


def test_late_response_cannot_replace_another_project(
    portal, planning, ixs, fixed_day
):
    portal.goto(portal.base + PAGE)
    portal.wait_for_load_state("networkidle")
    held = []
    portal.route(
        "**/screens/proyectos/AMK.008/planeacion/**",
        lambda route: held.append(route),
    )
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator("#ixs-tab-contenido")).to_contain_text(
        "Cargando planeación…"
    )
    other = copy.deepcopy(ixs[0])
    other["proyecto"]["id"] = "OTHER"
    portal.evaluate("data=>renderDashboardIXBSaaSRaaS(data)", other)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Planeación", exact=True
    ).click()
    expect(portal.locator("#ixs-plan-vacaciones")).to_contain_text("Ana Pérez")
    assert len(held) == 2
    for route in held:
        route.fulfill(
            json={
                "data": {
                    "ok": True,
                    "items": [],
                    "vacaciones": [],
                    "compromisos": [],
                },
                "meta": {},
            }
        )
    portal.wait_for_load_state("networkidle")
    expect(portal.locator(".ixs-title")).to_contain_text("OTHER")
    expect(portal.locator("#ixs-plan-vacaciones")).to_contain_text("Ana Pérez")
    expect(portal.locator("#ixs-azure-table tbody tr")).to_have_count(2)


def test_reference_planning_switches_view_and_hides_only_filters(
    portal, planning, fixed_day
):
    open_planning(portal)
    expect(portal.locator(".ixs-plan-kpis > .ixs-plan-kpi")).to_have_count(6)
    portal.get_by_role("button", name="Ocultar filtros", exact=True).click()
    expect(portal.locator(".ixs-azure-filters")).to_be_hidden()
    expect(portal.locator("#ixs-azure-table tbody tr")).to_have_count(2)
    expect(portal.locator("#ixs-azure-table")).to_be_visible()
    portal.get_by_role("button", name="Mostrar filtros", exact=True).click()
    expect(portal.locator(".ixs-azure-filters")).to_be_visible()
    tools = portal.locator(".ixs-exec-timeline-tools")
    tools.get_by_role("button", name="Lista", exact=True).click()
    expect(portal.locator(".ixs-timeline-list")).to_be_visible()
    expect(portal.locator(".ixs-timeline-gantt")).to_be_hidden()
    tools.get_by_role("button", name="Gantt", exact=True).click()
    expect(portal.locator(".ixs-timeline-gantt")).to_be_visible()
    portal.set_viewport_size({"width": 390, "height": 844})
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_planning_timeline_dates_holds_and_responsive_layout(
    portal, planning, ixs, fixed_day, enforced_csp, width
):
    data, _ = ixs
    data["hitosHistoricos"] = [
        {
            "nombre": "Discovery",
            "fechaInicioPlan": "2026-05-07",
            "fechaFinPlan": "2026-05-14",
        },
        {
            "nombre": "Development",
            "fechaInicioPlan": "2026-05-15",
            "fechaFinPlan": "2026-05-29",
        },
        {
            "nombre": "Deployment",
            "fechaInicioPlan": "2026-06-02",
            "fechaFinPlan": "2026-07-15",
        },
    ]
    data["proyecto"]["calendarioActual"] = {
        "current_stage": "Development",
        "finish": "2026-11-27",
        "stages": [
            {
                "name": "Discovery",
                "start": "2026-05-07",
                "finish": "2026-06-16",
            },
            {
                "name": "Development",
                "start": "2026-06-16",
                "finish": "2026-09-10",
            },
            {
                "name": "Deployment",
                "start": "2026-09-11",
                "finish": "2026-11-27",
            },
        ],
    }
    data["suspensiones"] = [
        {"fechaInicio": "2026-05-15", "fechaFin": "2026-06-05"},
        {"fechaInicio": "2026-07-07", "fechaFin": "2026-08-23"},
        {"fechaInicio": "2026-09-25", "fechaFin": "2026-10-15"},
    ]
    data["historialCompleto"] = [
        {
            "fase": "Discovery",
            "fechaInicio": "2026-05-07",
            "fechaFin": "2026-06-16",
            "enCurso": False,
        },
        {
            "fase": "Development",
            "fechaInicio": "2026-06-17",
            "fechaFin": "2026-09-10",
            "enCurso": False,
        },
        {
            "fase": "Deployment",
            "fechaInicio": "2026-09-11",
            "fechaFin": "2026-10-20",
            "enCurso": False,
        },
    ]
    data["hitosAdicionales"] = [
        {
            "tipo": "VoBo cliente",
            "fecha": "2026-10-26",
            "observacion": "Validación registrada",
        }
    ]
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.on(
        "console",
        lambda message: (
            errors.append(message.text)
            if "Content Security" in message.text
            else None
        ),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    open_planning(portal)
    chart = portal.locator("#ixs-gantt-historico")
    expect(chart).to_contain_text("Plan original")
    expect(chart).to_contain_text("Calendario vigente de Azure")
    expect(chart.locator(".plan-timeline-context")).to_have_count(0)
    expect(chart.locator(".plan-calendar-source")).to_have_count(0)
    expect(chart).to_contain_text("27/11/2026")
    expect(chart.locator(".plan-phase-bar.plan")).to_have_count(3)
    expect(chart.locator(".plan-phase-bar.execution")).to_have_count(3)
    expect(chart.locator(".plan-suspension")).to_have_count(3)
    expect(chart.locator(".plan-hold-boundary.start")).to_have_count(3)
    expect(chart.locator(".plan-hold-boundary.end")).to_have_count(3)
    hold_start = chart.get_by_role(
        "button", name="Inicio de suspensión · 15/05/2026", exact=True
    )
    hold_start.focus()
    hold_info = chart.locator(".plan-hold-info")
    expect(hold_info).to_be_visible()
    expect(hold_info).to_contain_text("Inicio: 15/05/2026 · Fin: 05/06/2026")
    expect(hold_start).to_have_attribute("data-phase", "Discovery")
    portal.keyboard.press("Escape")
    expect(hold_info).to_be_hidden()
    hold_end = chart.get_by_role(
        "button", name="Fin de suspensión · 15/10/2026", exact=True
    )
    hold_end.click()
    expect(hold_info).to_be_visible()
    expect(hold_info).to_contain_text("Inicio: 25/09/2026 · Fin: 15/10/2026")
    expect(hold_end).to_have_attribute("data-phase", "Deployment")
    portal.keyboard.press("Escape")
    expect(hold_info).to_be_hidden()
    chart.locator(".plan-chart-scroll").evaluate(
        "node => { node.scrollLeft = 0; }"
    )
    expect(chart.locator(".plan-group-title")).to_have_count(0)
    for phase in ("discovery", "development", "deployment"):
        expect(
            chart.locator(f".plan-phase-bar.execution.{phase}")
        ).to_have_count(1)
    expect(chart.locator(".plan-finish-line")).to_have_count(1)
    expect(chart.locator(".plan-baseline-finish-line")).to_have_count(1)
    expect(chart).to_contain_text("Fin original: 15/07/2026")
    assert chart.locator("[style]").count() == 0
    expect(
        portal.get_by_role("heading", name="Hitos y aprobaciones", exact=True)
    ).to_be_visible()
    expect(portal.locator(".plan-event-list")).to_contain_text("VoBo cliente")
    tiles = portal.locator(".ixs-plan-kpis .project-kpi-tile")
    expect(tiles).to_have_count(6)
    expect(tiles.nth(2)).to_have_attribute("data-tone", "red")
    expect(
        tiles.nth(2).get_by_role("img", name="Requiere atención")
    ).to_have_count(1)
    expect(tiles.nth(3)).to_have_attribute("data-tone", "violet")
    expect(
        tiles.nth(3).get_by_role("img", name="Requiere atención")
    ).to_have_count(0)
    trigger = portal.get_by_label("Información de Vencidos", exact=True)
    trigger.focus()
    portal.keyboard.press("Enter")
    expect(portal.locator(".plan-info[open] p")).to_contain_text(
        "fecha límite Dev"
    )
    portal.keyboard.press("Escape")
    expect(portal.locator(".plan-info[open]")).to_have_count(0)
    expect(portal.locator(".plan-document-links")).to_have_count(0)
    expect(portal.locator("[data-work-plan]")).to_have_count(0)
    history = portal.locator(".plan-history-disclosure")
    history.locator(":scope > summary").focus()
    portal.keyboard.press("Enter")
    expect(history).to_have_attribute("open", "")
    expect(
        history.locator(".plan-history-panel.holds .plan-history-item")
    ).to_have_count(3)
    expect(
        history.locator(".plan-history-panel.phases .plan-history-item")
    ).to_have_count(3)
    expect(history.locator(".plan-history-panel.phases")).to_contain_text(
        "20/10/2026"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    assert errors == []
    Path("tmp/ixs-planning-refresh").mkdir(exist_ok=True)
    portal.screenshot(
        path=f"tmp/ixs-planning-refresh/{width}.png", full_page=True
    )
    history.screenshot(path=f"tmp/ixs-planning-refresh/{width}-history.png")


def test_planning_marker_edits_its_own_saved_record(
    portal, planning, fixed_day
):
    _, _, calls, _ = planning
    open_planning(portal)
    portal.get_by_role(
        "button", name="Editar hito: Entrega adicional · 29/10/2026", exact=True
    ).click()
    form = portal.locator("#ixs-plan-form")
    expect(form.locator('[name="actividad"]')).to_have_value(
        "Entrega adicional"
    )
    form.locator('[name="actividad"]').fill("Entrega revisada")
    form.get_by_role("button", name="Guardar", exact=True).click()
    expect(portal.locator("#ixs-plan-modal")).to_have_count(0)
    assert calls[0][2]["uid"] == "hito/'1"
    assert calls[0][2]["actividad"] == "Entrega revisada"

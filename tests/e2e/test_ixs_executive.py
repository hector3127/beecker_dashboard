"""Ejecutivo IXB/SaaS/RaaS: diseño anterior y lecturas diferidas."""

import copy
import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_project_detail_entry import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)
PAGE = "/proyectos/AMK.008/"


@pytest.fixture
def ixs(portal, project_detail, monkeypatch):
    from apps.portal.api import project_detail as api

    data, _ = project_detail
    data.clear()
    data.update(
        json.loads(
            Path("tests/ejecutivo/project_integrated_expected.json").read_text(
                encoding="utf-8"
            )
        )[5]
    )
    responses = {
        "get_project_raid": {
            "ok": True,
            "totalRiesgos": 2,
            "totalPendientes": 0,
            "totalOportunidades": 3,
            "riesgos": [
                {
                    "id": 1,
                    "descripcion": "Accesos pendientes",
                    "impacto": "Alto",
                    "estado": "Active",
                },
                {"id": 1, "descripcion": "Duplicado"},
            ],
        },
        "tasks_dashboard": {
            "ok": True,
            "invOperativa": 2.5,
            "invComercial": 0,
            "totalHoras": 10.75,
            "nomenclatura": "AMK.008",
            "rango": {"fechaInicio": "2026-07-01", "fechaFin": "2026-10-23"},
            "tasks": [
                {"nombre": "Desarrollo", "horas": 8.25},
                {"nombre": "Inversión", "horas": 2.5},
                {"nombre": "Sin horas", "horas": 0},
            ],
        },
        "resources_dashboard": {
            "ok": True,
            "filas": [{"nombre": "  ANA PEREZ ", "activo": False}],
        },
        "stages_dashboard": {
            "ok": True,
            **{
                k: copy.deepcopy(data[k])
                for k in ("hitos", "historialCompleto", "suspensiones")
            },
        },
    }
    for source in responses:
        monkeypatch.setattr(
            api,
            source,
            lambda project, key=source: copy.deepcopy(responses[key]),
        )
    methods = dict(
        zip(
            [
                "obtenerRaidProyectoEjecutivoAzure",
                "obtenerResumenTasksTagsClockifyProyecto",
                "ixsRecursosLeer",
                "obtenerEtapasHistoricoAIProyecto",
            ],
            responses,
            strict=True,
        )
    )

    def rpc(route):
        name = route.request.url.rstrip("/").rsplit("/", 1)[-1]
        if name in methods:
            route.fulfill(json={"ok": True, "result": responses[methods[name]]})
        else:
            route.fallback()

    portal.route("**/api/rpc/**", rpc)
    return data, responses


@pytest.mark.parametrize("width", [1450, 390])
def test_executive_summary_and_details(portal, ixs, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    requests = []
    portal.on("request", lambda r: requests.append(r.url))
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#ixs-raid-issues")).to_have_text("0")
    expect(portal.locator("#ixs-tasks-content")).to_contain_text(
        "Inversión operativa"
    )
    expect(portal.locator("#ixs-tasks-content")).to_contain_text("2.5 h")
    expect(portal.locator("#ixs-tab-contenido")).not_to_contain_text(
        "Horas por recurso"
    )
    expect(portal.locator("#ixs-tab-contenido")).not_to_contain_text(
        "Distribución del avance"
    )
    expect(
        portal.get_by_role("heading", name="Requiere atención", exact=True)
    ).to_be_visible()
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    Path("tmp/ixs-executive-refresh").mkdir(exist_ok=True)
    portal.screenshot(
        path=f"tmp/ixs-executive-refresh/{width}.png", full_page=True
    )
    portal.get_by_role("button", name="Ver esfuerzo →", exact=True).click()
    expect(portal.locator(".ixs-nav button.active")).to_have_text("Esfuerzo")
    assert any("/screens/proyectos/AMK.008/raid/" in url for url in requests)
    assert not any("/api/rpc/" in url for url in requests)


def test_source_errors_and_return_to_executive(portal, ixs):
    _, responses = ixs
    responses["get_project_raid"] = {
        "ok": False,
        "error": "Azure no disponible",
    }
    responses["tasks_dashboard"] = {
        "ok": False,
        "error": "Clockify no disponible",
    }
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#ixs-risks-content")).to_have_text(
        "Azure: Azure no disponible"
    )
    expect(portal.locator("#ixs-tasks-content")).to_have_text(
        "No disponibles: Clockify no disponible"
    )
    expect(portal.locator(".ixs-kpis")).to_contain_text("42.8%")
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    responses["get_project_raid"] = {"ok": True, "riesgos": []}
    responses["tasks_dashboard"] = {"ok": True, "tasks": []}
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Ejecutivo", exact=True
    ).click()
    expect(portal.locator("#ixs-risks-content")).to_contain_text(
        "Sin riesgos Active / Proposed"
    )
    expect(portal.locator("#ixs-tasks-content")).to_contain_text(
        "Inversión operativa"
    )


def test_source_text_is_safe(portal, ixs):
    data, responses = ixs
    text = '<img src=x onerror="window.ixsInjected=true">'
    data["filasRecursosCompleto"][0]["nombre"] = text
    data["hitosAdicionales"][0]["tipo"] = text
    responses["get_project_raid"]["riesgos"][0]["descripcion"] = text
    responses["tasks_dashboard"]["tasks"][0]["nombre"] = text
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#ixs-risks-content")).to_contain_text(text)
    expect(portal.locator("#ixs-tasks-content")).not_to_contain_text(text)
    assert portal.locator("#ixs-tab-contenido img").count() == 0
    assert portal.evaluate("window.ixsInjected") is None


def test_transport_errors_recover_on_return(portal, ixs):
    def fail(route):
        route.abort("failed")

    for suffix in ("raid", "tasks"):
        portal.route(f"**/screens/proyectos/AMK.008/{suffix}/", fail)
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#ixs-risks-content")).to_contain_text("Error Azure:")
    expect(portal.locator("#ixs-tasks-content")).to_contain_text(
        "Error Clockify:"
    )
    for suffix in ("raid", "tasks"):
        portal.unroute(f"**/screens/proyectos/AMK.008/{suffix}/", fail)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Ejecutivo", exact=True
    ).click()
    expect(portal.locator("#ixs-risks-content")).to_contain_text(
        "Accesos pendientes"
    )
    expect(portal.locator("#ixs-tasks-content")).to_contain_text(
        "Inversión operativa"
    )


def test_late_responses_do_not_replace_a_new_executive(portal, ixs):
    held = []

    def hold(route):
        # Hold only the first executive's reads. Effort also reads tasks now.
        if any(r.request.url == route.request.url for r in held):
            route.fallback()
        else:
            held.append(route)

    for suffix in ("raid", "tasks"):
        portal.route(f"**/screens/proyectos/AMK.008/{suffix}/", hold)
    with (
        portal.expect_request("**/screens/proyectos/AMK.008/raid/"),
        portal.expect_request("**/screens/proyectos/AMK.008/tasks/"),
    ):
        portal.goto(portal.base + PAGE)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Esfuerzo", exact=True
    ).click()
    for suffix in ("raid", "tasks"):
        portal.unroute(f"**/screens/proyectos/AMK.008/{suffix}/", hold)
    portal.locator(".ixs-nav").get_by_role(
        "button", name="Ejecutivo", exact=True
    ).click()
    expect(portal.locator("#ixs-risks-content")).to_contain_text(
        "Accesos pendientes"
    )
    expect(portal.locator("#ixs-tasks-content")).to_contain_text(
        "Inversión operativa"
    )
    assert len(held) == 2
    for route in held:
        route.fulfill(
            json={
                "data": {"ok": False, "error": "Respuesta anterior"},
                "meta": {},
            }
        )
    portal.wait_for_load_state("networkidle")
    expect(portal.locator("#ixs-risks-content")).to_contain_text(
        "Accesos pendientes"
    )
    expect(portal.locator("#ixs-tasks-content")).to_contain_text(
        "Inversión operativa"
    )


@pytest.mark.parametrize("width", [1450, 390])
def test_completed_milestones_and_contained_panels(portal, ixs, width):
    data, _ = ixs
    data["kpisExtra"]["pctCumplimientoFinanciero"] = 160.8
    for item in data["historialCompleto"]:
        item["enCurso"] = False
        item["fechaFin"] = "2026-10-01"
    for item in data["hitos"]:
        item["fechaFinPlan"] = "2026-10-01"
    data["hitosAdicionales"] = []
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    view = portal.locator(".ixs-exec-view")
    expect(view.locator(":scope > section.ixs-card")).to_have_count(5)
    expect(view.locator(".ixs-exec-context")).to_have_count(0)
    expect(view.locator(".ixs-exec-overview .ixs-kpi")).to_have_count(7)
    expect(view.locator(".exec-milestone-note")).to_have_text(
        "Sin hitos próximos."
    )
    expect(view.locator(".exec-milestone-group")).to_have_count(1)
    expect(view.locator("#ixs-raid-issues")).to_have_text("0")
    expect(view.locator("#ixs-tasks-content")).to_contain_text("3 h")
    expect(view.locator(".exec-legend")).to_have_count(0)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 1"
    )
    portal.screenshot(
        path=f"tmp/ixs-executive-refresh/{width}-completed.png",
        full_page=True,
    )


def test_current_azure_dates_override_historical_finish(portal, ixs):
    data, _ = ixs
    data["proyecto"].update(
        {
            "fechaInicio": "2026-05-07",
            "fechaFinEstimada": "2026-11-27",
            "nivelRiesgoFecha": "Medio",
            "calendarioActual": {
                "source": "Azure Iterations",
                "available": True,
                "start": "2026-05-07",
                "finish": "2026-11-27",
                "current_stage": "Deployment",
            },
        }
    )
    portal.goto(portal.base + PAGE)
    expect(portal.locator(".ixs-head-right")).to_contain_text("Deployment")
    overview = portal.locator(".exec-overview-body")
    expect(overview).to_contain_text("Fin de Deployment")
    expect(overview).to_contain_text("27/11/2026")
    expect(overview).to_contain_text("Desviación de tiempo")
    expect(overview).not_to_contain_text("Salida a PRD")


@pytest.mark.parametrize("published_stage", ["Development", None])
def test_header_uses_eva_stage_before_calendar(portal, ixs, published_stage):
    data, _ = ixs
    data["proyecto"].update(
        cierreAzure={"stage": published_stage},
        calendarioActual={"current_stage": "Discovery"},
    )
    portal.goto(portal.base + PAGE)
    expect(portal.locator(".ixs-head-right")).to_contain_text(
        published_stage or "Discovery"
    )


def test_finalized_project_has_consistent_header_and_historical_alerts(
    portal, ixs
):
    data, _ = ixs
    data["presupuesto"].update(
        {"budget": 61, "burn": 92.75, "etc": -31.75, "consumoDisponible": True}
    )
    data["cerrado"] = True
    data["finalizacion"] = {
        "closed": True,
        "date": "2026-10-20",
        "evidence": "END",
    }
    data["proyecto"].update(
        {
            "estadoGeneral": "FINALIZADO",
            "nivelRiesgoFecha": "No aplica",
            "calendarioActual": {
                "current_stage": "Deployment",
                "finish": "2026-11-27",
            },
        }
    )
    data["kpisExtra"]["pctCumplimientoFinanciero"] = 160.8
    portal.goto(portal.base + PAGE)
    expect(portal.locator(".ixs-head-right")).to_contain_text("Finalizado")
    expect(portal.locator(".ixs-exec-overview")).to_contain_text("FINALIZADO")
    expect(portal.locator(".ixs-exec-overview")).to_contain_text("20/10/2026")
    expect(portal.locator(".ixs-exec-overview")).to_contain_text(
        "Fecha de finalización"
    )
    expect(portal.locator(".exec-attention")).to_contain_text(
        "Sobreconsumo de horas al cierre"
    )
    expect(portal.locator(".exec-attention")).not_to_contain_text(
        "Avance de hitos por debajo del plan"
    )
    expect(portal.locator(".exec-attention")).not_to_contain_text(
        "Riesgo en fecha"
    )
    expect(portal.locator(".ixs-exec-overview")).to_contain_text("42.8%")


@pytest.mark.parametrize("width", [1450, 390])
def test_kpi_information_mouse_keyboard_and_touch(portal, ixs, width):
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    view = portal.locator(".ixs-exec-view")
    expect(view.locator("#ixs-tasks-content")).to_contain_text("3 h")
    expect(view.locator(".exec-kpi-info")).to_have_count(15)
    expect(
        view.locator(".exec-kpi-info summary .project-info-letter")
    ).to_have_count(15)
    trigger = view.get_by_label("Información de Avance", exact=True)
    detail = trigger.locator("..")
    tooltip = detail.get_by_role("tooltip")
    if width > 700:
        trigger.hover()
    else:
        trigger.click()
    expect(tooltip).to_be_visible()
    expect(tooltip).to_contain_text("work items cerrados")
    box = tooltip.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= width
    portal.screenshot(
        path=f"tmp/ixs-executive-refresh/{width}-info.png", full_page=True
    )
    trigger.press("Escape")
    expect(tooltip).to_be_hidden()
    other = view.get_by_label("Información de Saldo", exact=True)
    other.focus()
    expect(other.locator("..").get_by_role("tooltip")).to_be_visible()
    other.press("Escape")
    expect(other.locator("..").get_by_role("tooltip")).to_be_hidden()
    assert portal.evaluate("document.documentElement.scrollWidth<=innerWidth+1")


def test_summary_only_project_uses_modular_raas_view(portal, ixs, monkeypatch):
    from apps.portal.api import project_detail as api

    data, _ = ixs
    data["proyecto"]["id"] = "AMK.008_S5"
    data["proyecto"]["nombre"] = "Gestión trabajadores No Asignados"
    monkeypatch.setattr(
        api, "get_available_filters", lambda: {"proyectos": [], "clientes": []}
    )
    monkeypatch.setattr(
        api, "summary_project_row", lambda pid: {"Servicio": "RaaS"}
    )
    portal.goto(portal.base + "/proyectos/AMK.008_S5/")
    expect(portal.locator(".ixs-nav")).to_be_visible()
    expect(portal.locator(".ixs-title")).to_contain_text("AMK.008_S5")
    expect(
        portal.get_by_role("heading", name="Panorama del proyecto", exact=True)
    ).to_be_visible()
    expect(portal.locator(".ixs-exec-view")).to_be_visible()


def test_azure_epic_closure_without_date_does_not_invent_historical_date(
    portal, ixs
):
    data, _ = ixs
    data["cerrado"] = True
    data["finalizacion"] = {
        "closed": True,
        "date": None,
        "source": "Azure Epics",
        "evidence": "Todas las épicas del bloque cerradas",
    }
    data["proyecto"]["estadoGeneral"] = "FINALIZADO"
    portal.goto(portal.base + PAGE)
    expect(portal.locator(".ixs-head-right")).to_contain_text("Finalizado")
    expect(portal.locator(".ixs-exec-overview")).to_contain_text(
        "Cierre confirmado en Azure"
    )
    expect(portal.locator(".exec-summary")).to_contain_text(
        "todas las épicas del bloque están cerradas en Azure"
    )
    expect(portal.locator(".exec-attention")).to_contain_text(
        "fecha de cierre no informada"
    )


def test_azure_progress_and_missing_costs_are_explained(portal, ixs):
    data, _ = ixs
    data["hitosFuente"] = "Azure"
    data["proyecto"].pop("datosFaltantes", None)
    data["avance"].update(
        {
            "pct": 33.3,
            "indiceRitmo": 0.48,
            "fuente": "Azure Iterations y work items",
        }
    )
    data["kpisExtra"].update(
        {
            "costosDisponibles": False,
            "costoEstimado": 0,
            "pctCumplimientoFinanciero": 0,
        }
    )
    data["hitos"] = [
        {
            "nombre": "Discovery",
            "estado": "Completado",
            "fechaInicioPlan": "2026-11-09",
            "fechaFinPlan": "2026-11-13",
        },
        {
            "nombre": "Development",
            "estado": "En curso",
            "fechaInicioPlan": "2026-11-16",
            "fechaFinPlan": "2026-11-26",
        },
        {
            "nombre": "Deployment",
            "estado": "Pendiente",
            "fechaInicioPlan": "2026-11-27",
            "fechaFinPlan": "2026-12-03",
        },
    ]
    portal.goto(portal.base + PAGE)
    overview = portal.locator(".ixs-exec-overview")
    expect(overview).to_contain_text("33.3%")
    expect(overview).to_contain_text("Presupuesto (hrs)")
    expect(overview).not_to_contain_text("-100%")
    expect(portal.locator(".exec-summary")).to_contain_text(
        "presupuestadas"
    )
    expect(portal.locator(".exec-milestone-groups")).to_contain_text("En curso")
    expect(portal.locator(".exec-milestone-groups")).to_contain_text(
        "Pendiente"
    )


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_original_cost_indicators_replace_margin(portal, ixs, width):
    data, _ = ixs
    data["kpisExtra"].update(
        {
            "costoEstimado": 100,
            "costoReal": 160.8,
            "pctCumplimientoFinanciero": 160.8,
            "costosDisponibles": True,
        }
    )
    data["presupuesto"].update(
        {"budget": 61, "burn": 92.75, "etc": -31.75, "consumoDisponible": True}
    )
    requests = []
    portal.on("request", lambda r: requests.append(r.url))
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    financial = portal.locator("#ixs-financial-compliance")
    budget = portal.locator("#ixs-budget-hours")
    expect(financial.locator(".value")).to_have_text("+52%")
    expect(financial).to_have_attribute("data-tone", "red")
    expect(
        financial.get_by_role("img", name="Requiere atención")
    ).to_have_count(1)
    expect(financial.locator(".desc")).to_have_text(
        "152% consumido del presupuesto"
    )
    expect(budget.locator(".value")).to_have_text("61")
    expect(budget).to_have_attribute("data-tone", "violet")
    expect(budget.get_by_role("img", name="Requiere atención")).to_have_count(0)
    expect(budget).not_to_contain_text("Gastado:")
    expect(budget).not_to_contain_text("Resta:")
    expect(portal.locator(".ixs-exec-overview .ixs-kpi").nth(2)).to_have_id(
        "ixs-budget-hours"
    )
    expect(financial.locator("progress")).to_have_count(0)
    expect(budget.locator("progress")).to_have_count(0)
    expect(portal.locator(".ixs-exec-overview")).not_to_contain_text(
        "Margen bruto"
    )
    assert not any("/margen/" in url for url in requests)
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    portal.screenshot(
        path=f"tmp/ixs-executive-refresh/{width}-cost-cards.png", full_page=True
    )


def test_azure_finalization_date_is_not_the_iteration_finish(portal, ixs):
    data, _ = ixs
    data["cerrado"] = True
    data["finalizacion"] = {
        "closed": True,
        "date": "2026-11-09",
        "source": "Azure Epics",
        "evidence": "Todas las épicas del bloque cerradas",
    }
    data["proyecto"].update(
        {
            "estadoGeneral": "FINALIZADO",
            "calendarioActual": {
                "finish": "2026-11-27",
                "current_stage": "Deployment",
            },
        }
    )
    portal.goto(portal.base + PAGE)
    overview = portal.locator(".ixs-exec-overview")
    expect(overview).to_contain_text("09/11/2026")
    expect(overview).not_to_contain_text("27/11/2026")
    expect(portal.locator(".exec-summary")).to_contain_text(
        "Proyecto finalizado el 09/11/2026"
    )


def test_azure_hours_budget_does_not_require_cost_rates(portal, ixs):
    data, _ = ixs
    data["presupuesto"].update(
        {
            "budget": 520,
            "burn": 274.21,
            "etc": 245.79,
            "consumoDisponible": True,
        }
    )
    data["kpisExtra"].update(
        {
            "costosDisponibles": False,
            "costoEstimado": 0,
            "pctCumplimientoFinanciero": 0,
        }
    )
    portal.goto(portal.base + PAGE)
    card = portal.locator("#ixs-financial-compliance")
    expect(card).to_contain_text("Desviación del presupuesto")
    expect(card.locator(".value")).to_have_text("-47.3%")
    expect(card.locator(".desc")).to_have_text(
        "52.7% consumido del presupuesto"
    )
    expect(portal.locator(".exec-summary")).not_to_contain_text(
        "Costos pendientes"
    )
    expect(portal.locator("#ixs-budget-hours .value")).to_have_text("520")


@pytest.mark.parametrize(
    "budget,burn,available,expected",
    [
        (61, 61, True, "0%"),
        (61, 0, True, "-100%"),
        (61, 0, False, "—"),
        (0, 10, True, "—"),
    ],
)
def test_budget_deviation_keeps_zero_and_pending_distinct(
    portal, ixs, budget, burn, available, expected
):
    data, _ = ixs
    data["presupuesto"].update(
        budget=budget, burn=burn, consumoDisponible=available
    )
    portal.goto(portal.base + PAGE)
    expect(portal.locator("#ixs-financial-compliance .value")).to_have_text(
        expected
    )
    expect(portal.locator("#ixs-financial-compliance progress")).to_have_count(
        1 if expected != "—" and burn <= budget else 0
    )


@pytest.mark.parametrize("width", [1450, 1000, 768, 390])
def test_cost_time_quality_and_registered_decisions(portal, ixs, width):
    data, _ = ixs
    data.update(
        hitosFuente="Azure",
        hitosHistoricos=[
            {
                "nombre": "Deployment",
                "fechaInicioPlan": "2026-07-01",
                "fechaFinPlan": "2026-07-15",
            }
        ],
    )
    data["proyecto"].update(
        calendarioActual={"finish": "2026-11-27", "stages": []},
        cierreAzure={
            "quality": {
                "available": True,
                "pending": 7,
                "cut": "2026-11-24",
                "stages": [
                    {"name": "Discovery", "overduePending": 2},
                    {"name": "Development", "overduePending": 5},
                    {"name": "Deployment", "overduePending": 0},
                ],
            }
        },
    )
    registry = {
        "ok": True,
        "registros": [
            {
                "id": 7,
                "tipo": "Risk",
                "estado": "Active",
                "titulo": "Cambio de alcance",
                "asignadoA": "Ana",
                "riskDetalle": {
                    "planMitigacion": "Validar alcance con el cliente",
                    "fechaSeguimiento": "2026-11-27",
                },
            }
        ],
    }
    actions = {
        "ok": True,
        "acciones": {
            "filas": [
                {
                    "uid": "a1",
                    "accion": "Revisar presupuesto",
                    "responsable": "Luis",
                    "fechaLimite": "2026-11-28",
                    "estado": "Pendiente",
                }
            ]
        },
    }
    portal.route(
        "**/screens/proyectos/AMK.008/raid-registro/",
        lambda route: route.fulfill(json={"data": registry, "meta": {}}),
    )
    portal.route(
        "**/screens/proyectos/AMK.008/acciones/?*",
        lambda route: route.fulfill(json={"data": actions, "meta": {}}),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    tiles = portal.locator(".ixs-exec-overview .ixs-kpi")
    expect(tiles.nth(4).locator(".value")).to_have_text("+135 d")
    expect(tiles.nth(4)).to_contain_text("Original: 15/07/2026")
    expect(tiles.nth(4)).to_contain_text("27/11/2026")
    expect(tiles.nth(5).locator(".value")).to_have_text("7")
    expect(tiles.nth(5)).to_contain_text("Development: 5")
    expect(tiles.nth(5)).to_have_attribute("data-tone", "red")
    records = portal.locator("#ixs-followup-records")
    expect(records).to_contain_text("Cambio de alcance")
    expect(records).to_contain_text("Revisar presupuesto")
    expect(records).not_to_contain_text("Validar alcance con el cliente")
    expect(records).not_to_contain_text("Responsable:")
    expect(records).not_to_contain_text("Fecha compromiso:")
    expect(records).not_to_contain_text("null")
    expect(portal.locator(".exec-cause-pending")).to_have_count(0)
    for trigger in tiles.locator(".exec-kpi-info > summary").all():
        expect(trigger).to_have_text("i")
        assert trigger.locator("svg").count() == 0
    if width < 700:
        assert portal.locator(".exec-count").evaluate_all("""
        rows => rows.every(row => {
          const help=row.querySelector('summary').getBoundingClientRect();
          const value=row.querySelector('b').getBoundingClientRect();
          return value.top >= help.bottom;
        })""")
    assert portal.evaluate(
        "document.documentElement.scrollWidth<=innerWidth+1"
    )
    portal.screenshot(
        path=f"tmp/ixs-executive-refresh/{width}-pillars.png", full_page=True
    )
    expect(records.locator(".exec-record-plan,.exec-record-meta")).to_have_count(0)


@pytest.mark.parametrize("width", [1450, 390])
def test_status_explains_its_reason_on_hover_keyboard_and_touch(
    portal, ixs, width
):
    data, _ = ixs
    data["proyecto"]["estadoGeneral"] = "EN RIESGO"
    data["presupuesto"].update(
        budget=61, burn=92.75, pctConsumoRaw=152, consumoDisponible=True
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    state = portal.get_by_label("Motivos del estado EN RIESGO", exact=True)
    tooltip = state.locator("..").get_by_role("tooltip")
    expect(tooltip).to_be_hidden()
    if width > 700:
        state.hover()
    else:
        state.click()
    expect(tooltip).to_be_visible()
    expect(tooltip).to_contain_text("Presupuesto excedido en 52%")
    expect(tooltip).to_contain_text("93 h consumidas de 61 h")
    expect(tooltip).not_to_contain_text("92.75")
    assert tooltip.evaluate("e => getComputedStyle(e).letterSpacing") == "normal"
    assert portal.locator('.exec-followup').evaluate(
        "e => e.firstElementChild.classList.contains('exec-risk-section')"
    )
    expect(tooltip).not_to_contain_text("Cambio de alcance")
    box = tooltip.bounding_box()
    assert box and box["x"] >= 0 and box["x"] + box["width"] <= width
    portal.screenshot(
        path=f"tmp/ixs-executive-refresh/{width}-state-reason.png",
        full_page=True,
    )
    state.press("Escape")
    expect(tooltip).to_be_hidden()
    portal.keyboard.press("Tab")
    state.focus()
    expect(tooltip).to_be_visible()
    state.press("Escape")
    expect(tooltip).to_be_hidden()

@pytest.mark.parametrize("width", [1450, 390])
def test_followup_types_have_distinct_semantic_styles(portal, ixs, width):
    portal.route(
        "**/screens/proyectos/AMK.008/raid-registro/",
        lambda route: route.fulfill(json={"data": {"ok": True, "registros": [
            {"id": 81, "tipo": "Risk", "estado": "Active", "titulo": "Riesgo de alcance"},
            {"id": 82, "tipo": "Issue", "estado": "Active", "titulo": "Falta de insumos"},
        ]}, "meta": {}}),
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    risk = portal.locator("#ixs-followup-records .exec-record-type.risk")
    issue = portal.locator("#ixs-followup-records .exec-record-type.issue")
    expect(risk).to_have_text("Riesgo")
    expect(issue).to_have_text("Issue")
    assert risk.evaluate("e=>getComputedStyle(e).backgroundColor") != issue.evaluate("e=>getComputedStyle(e).backgroundColor")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    Path("tmp/operations-consistency").mkdir(exist_ok=True)
    portal.screenshot(path=f"tmp/operations-consistency/{width}.png", full_page=True)

@pytest.mark.parametrize("width", [1450, 390])
def test_original_plan_phases_are_saved_from_timeline(portal, ixs, width):
    data, _ = ixs
    data["hitosFuente"] = "Azure"
    data["hitosHistoricos"] = []
    data["proyecto"]["calendarioActual"] = {"finish": "2026-12-23", "stages": []}
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    tile = portal.locator(".ixs-exec-overview .ixs-kpi").nth(4)
    expect(tile).to_contain_text("Sin plan original para comparar")
    expect(tile.locator("[data-original-plan]")).to_have_count(0)
    portal.get_by_role("button", name="Planeación", exact=True).click()
    portal.get_by_role("button", name="Definir plan original", exact=True).click()
    dialog = portal.get_by_role("dialog", name="Plan original", exact=True)
    expect(dialog).to_be_visible()
    expect(dialog.get_by_label("Fin Deployment", exact=True)).to_have_value("")
    Path("tmp/original-plan").mkdir(exist_ok=True)
    portal.screenshot(path=f"tmp/original-plan/{width}-phase-form.png", full_page=True)
    for phase, start, finish in [
        ("Discovery", "2026-11-17", "2026-11-20"),
        ("Development", "2026-11-21", "2026-12-15"),
        ("Deployment", "2026-12-16", "2026-12-23"),
    ]:
        dialog.get_by_label(f"Inicio {phase}", exact=True).fill(start)
        dialog.get_by_label(f"Fin {phase}", exact=True).fill(finish)
    dialog.get_by_role("button", name="Guardar plan original").click()
    expect(dialog).to_have_count(0)
    expect(portal.locator(".plan-phase-bar.plan")).to_have_count(3)
    expect(portal.locator(".plan-phase-bar.plan title").first).to_contain_text("17/11/2026")
    portal.get_by_role("button", name="Ejecutivo", exact=True).click()
    expect(tile.locator(".value")).to_have_text("En tiempo")
    expect(tile).to_have_attribute("data-tone", "green")
    portal.reload()
    expect(tile.locator(".value")).to_have_text("En tiempo")
    portal.get_by_role("button", name="Planeación", exact=True).click()
    portal.get_by_role("button", name="Editar plan original", exact=True).click()
    dialog = portal.get_by_role("dialog", name="Plan original", exact=True)
    expect(dialog.get_by_label("Fin Deployment", exact=True)).to_have_value("2026-12-23")
    expect(dialog.get_by_label("Inicio Discovery", exact=True)).to_have_value("2026-11-17")
    dialog.get_by_label("Fin Deployment", exact=True).fill("2026-12-20")
    dialog.get_by_label("Motivo del registro o cambio").fill("Corrección aprobada")
    dialog.get_by_role("button", name="Guardar plan original").click()
    expect(dialog).to_have_count(0)
    portal.get_by_role("button", name="Ejecutivo", exact=True).click()
    expect(tile.locator(".value")).to_have_text("+3 d")
    expect(tile).to_have_attribute("data-tone", "red")
    portal.get_by_role("button", name="Planeación", exact=True).click()
    portal.get_by_role("button", name="Editar plan original", exact=True).click()
    dialog = portal.get_by_role("dialog", name="Plan original", exact=True)
    expect(dialog.get_by_label("Fin Deployment", exact=True)).to_have_value("2026-12-20")
    dialog.get_by_text("Historial de cambios", exact=True).click()
    dialog.locator(".original-plan-history details").nth(1).locator("summary").click()
    dialog.locator(".original-plan-history details").first.locator("summary").click()
    expect(dialog).to_contain_text("23/12/2026")
    expect(dialog).to_contain_text("Corrección aprobada")
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    Path("tmp/original-plan").mkdir(exist_ok=True)
    portal.screenshot(path=f"tmp/original-plan/{width}.png", full_page=True)
    portal.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(portal.get_by_role("button", name="Editar plan original", exact=True)).to_be_focused()

@pytest.mark.parametrize("width", [1450, 390])
def test_advance_value_explains_its_actual_calculation(portal, ixs, width):
    data, _ = ixs
    data["avance"].update(pct=35, fuente="Azure Iterations y work items", desglose={
        "pctFases": 70, "pctWorkItems": 35,
        "workItemsCerrados": 7, "workItemsTotal": 20,
    })
    portal.set_viewport_size({"width": width, "height": 1000})
    portal.goto(portal.base + PAGE)
    tile = portal.locator(".ixs-exec-overview .ixs-kpi").nth(1)
    trigger = tile.get_by_label("Explicación del avance", exact=True)
    tip = tile.locator(".exec-progress-tip")
    expect(tile.locator(".value")).to_have_text("35%")
    trigger.hover()
    expect(tip).to_be_visible()
    expect(tip).to_contain_text("Fases (fechas y estado): 70%")
    expect(tip).to_contain_text("7 de 20 cerrados (35%)")
    expect(tip).to_contain_text("Se toma el menor: 35%")
    portal.keyboard.press("Escape")
    expect(tip).not_to_be_visible()
    trigger.focus()
    portal.keyboard.press("Enter")
    expect(tip).to_be_visible()
    portal.keyboard.press("Escape")
    trigger.click()
    expect(tip).to_be_visible()
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    Path("tmp/progress-info").mkdir(exist_ok=True)
    portal.screenshot(path=f"tmp/progress-info/{width}.png", full_page=True)

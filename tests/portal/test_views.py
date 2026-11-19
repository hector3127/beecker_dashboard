"""Vistas Ejecutiva, Operativa y Comercial."""

from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.test import RequestFactory

from apps.portal import views
from apps.portal.constants import FACTURABILITY_CACHE_PREFIX
from apps.portal.services.eva1 import build_eva1_view
from apps.portal.services.eva2 import build_eva2_view
from apps.portal.services.eva_loader import Eva1Load, Eva2Load
from apps.portal.services.facturability_loader import MonthSources
from apps.portal.services.portfolio_loader import PortfolioLoad
from apps.portal.services.project_loader import ProjectDashboardLoad
from apps.portal.services.time_cost import summarize_time_cost
from tests.portal.builders import make_project

pytestmark = pytest.mark.django_db

LOADED_AT = datetime(
    2026, 10, 12, 10, 24, tzinfo=ZoneInfo("America/Mexico_City")
)


@pytest.fixture(autouse=True)
def no_real_eva1(monkeypatch):
    """Operativa lee EVA 1; en pruebas nunca se consulta la hoja MPB."""
    monkeypatch.setattr(
        "apps.portal.views.load_eva1",
        lambda *args, **kwargs: Eva1Load(
            view=build_eva1_view([]),
            error="",
        ),
    )
    monkeypatch.setattr(
        "apps.portal.views.load_eva2",
        lambda **kwargs: Eva2Load(view=build_eva2_view([]), error=""),
    )
    cache.clear()


def stub_portfolio(monkeypatch, projects=(), error=""):
    monkeypatch.setattr(
        "apps.portal.services.executive_population.population",
        lambda: [{"id": p.project_id} for p in projects],
    )
    load = PortfolioLoad(
        projects=tuple(projects),
        error=error,
        loaded_at=LOADED_AT,
    )
    monkeypatch.setattr(
        "apps.portal.views.load_portfolio", lambda *args, **kwargs: load
    )
    source_projects = tuple(
        SimpleNamespace(
            project_id=p.project_id,
            name=p.name,
            client=p.client,
            manager=p.delivery_manager,
            service=p.service,
            budget=p.budget_hours,
            burn=p.burn_hours,
            etc=p.etc_hours,
            progress=p.progress_percent,
            start="01/01/26",
            end="31/12/26",
            risk_titles=(),
            renewal_days=-p.delay_days,
        )
        for p in projects
    )
    monkeypatch.setattr(
        "apps.portal.views.load_eva2",
        lambda **kwargs: SimpleNamespace(
            view=SimpleNamespace(
                projects=source_projects,
                total_projects=len(source_projects),
                time_cost=summarize_time_cost(projects),
            ),
            error=error,
        ),
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.eva_projects",
        lambda *args: tuple(projects),
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.remaining_days",
        lambda p: p.renewal_days,
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.tagged_investment",
        lambda *args, **kwargs: {
            "complete": False,
            "totals": {},
            "by_project": {},
        },
    )
    monkeypatch.setattr(
        "apps.portal.services.operational_sources.manager_monthly_history",
        lambda *args: {"complete": False},
    )

    def account_data(client_name):
        return {
            "ok": True,
            "proyectos": [
                {
                    "id": p.project_id,
                    "nombre": p.name,
                    "servicio": p.service,
                    "budget": p.budget_hours,
                    "burn": p.burn_hours,
                    "estado": p.status_category,
                    "atrasado": p.delay_days > 0,
                    "excedido": p.burn_hours > p.budget_hours,
                }
                for p in projects
                if p.client == client_name
            ],
        }

    monkeypatch.setattr(
        "apps.ejecutivo.account_rpc.get_account_view",
        account_data,
    )


def portfolio():
    return [
        make_project(project_id="1", name="Alpha", client="ACME"),
        make_project(
            project_id="2",
            name="Portal Pacientes",
            client="Clinica Sur",
            service="T&M",
            delivery_manager="Alberto",
            health="Crítica",
            delay_days=12,
        ),
        make_project(
            project_id="3",
            name="HIS",
            delivery_manager="Alberto",
            health="Crítica",
            burn_hours=125.0,
        ),
        make_project(project_id="4", status_category="En Pausa"),
    ]


def operativa_block(params=None):
    """Contexto que la API de Operativa entrega para un bloque."""
    request = RequestFactory().get("/operativa/datos/", params or {})
    request.user = AnonymousUser()
    return views.operativa_block_context(request)


def test_executive_shows_the_selected_period(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    response = client.get("/")
    html = response.content.decode()

    assert response.status_code == 200
    assert "01/01/2026" in html
    assert "31/12/2026" in html


def test_executive_without_projects_still_renders_cost_block(
    client, monkeypatch
):
    stub_portfolio(monkeypatch)

    html = client.get("/").content.decode()

    assert 'id="executive-cost"' in html


def test_executive_shows_sheets_error_without_failing(client, monkeypatch):
    stub_portfolio(monkeypatch, error="Falta configurar el dashboard.")

    response = client.get("/")

    # La portada ya no lee Sheets: se arma con los cortes preparados.
    assert response.status_code == 200


def test_operational_counts_real_projects(monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    context = operativa_block({"bloque": "eva3"})

    assert context["summary"].in_progress == 3
    assert context["summary"].paused == 1
    assert [item.name for item in context["managers"]] == [
        "Alberto",
        "Laura Vega",
    ]
    assert [segment.label for segment in context["donut"]] == [
        "En tiempo",
        "En riesgo",
        "Críticos",
    ]
    assert "T&M" in context["services"]


def test_operational_filters_by_service_and_client(monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    by_service = operativa_block({"servicio": "T&M", "bloque": "eva3"})
    by_client = operativa_block({"cuenta": "Clinica Sur", "bloque": "eva3"})
    nothing = operativa_block({"servicio": "IXB", "bloque": "eva3"})

    assert by_service["summary"].in_progress == 1
    assert by_client["summary"].in_progress == 1
    assert nothing["has_projects"] is False
    assert by_service["selected_service"] == "T&M"
    assert by_client["selected_client"] == "Clinica Sur"
    # Las opciones de los filtros salen de todo el portafolio, no del filtrado.
    assert by_service["services"] == nothing["services"] == ["AER", "T&M"]


def test_operational_without_projects(monkeypatch):
    stub_portfolio(monkeypatch)

    context = operativa_block({"bloque": "eva3"})

    assert context["has_projects"] is False
    assert context["summary"].in_progress == 0
    assert context["managers"] == []


def test_operational_shows_sheets_error(monkeypatch):
    stub_portfolio(monkeypatch, error="Falta configurar el dashboard.")

    context = operativa_block({"bloque": "eva3"})

    assert "Falta configurar el dashboard." in context["source_errors"]


def test_commercial_reads_backlog_without_example_figures(client, monkeypatch):
    from tests.fakes import InMemorySheetRepository

    monkeypatch.setattr(
        "apps.portal.services.commercial_view.build_sheet_repository",
        lambda: InMemorySheetRepository(
            {
                "Backlog_Proyectos": [
                    ["Account Name", "Opportunity Name", "Opportunity Stage"],
                ],
            }
        ),
    )
    response = client.get("/comercial/")
    html = response.content.decode()

    assert response.status_code == 200
    assert "Cifras de ejemplo" not in html
    assert response.context["count"] == 0


def test_login_is_required_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    for path in ("/", "/operativa/", "/comercial/"):
        response = client.get(path)

        assert response.status_code == 302
        assert response.url.startswith("/admin/login/")


def test_only_get_is_allowed(client):
    assert client.post("/operativa/").status_code == 405


def test_unlisted_operational_paths_are_404(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    for path in (
        "/operativa/en-ejecucion/",
        "/operativa/en-tiempo/",
        "/operativa/suspendidos/",
    ):
        assert client.get(path).status_code == 404


def test_new_pages_require_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    for path in ("/operativa/delivery-manager/alberto/",):
        assert client.get(path).status_code == 302


def stub_eva1(monkeypatch, rows=(), error=""):
    load = Eva1Load(view=build_eva1_view(list(rows)), error=error)
    monkeypatch.setattr(
        "apps.portal.views.load_eva1", lambda *args, **kwargs: load
    )


def eva_row(**overrides):
    row = {
        "idProyecto": "AER.001",
        "cliente": "ACME",
        "servicio": "AER",
        "nombre": "Backlog",
        "deliveryManager": "Laura Vega",
        "fte": 2,
        "ftePorRol": {"DEV": 2},
        "fechaInicio": "2026-01-01",
        "fechaFin": "2026-10-20",
        "budget": 1000,
        "burn": 1100.5,
        "avance": 110.1,
        "renewalDias": 8,
        "etc": -100.5,
    }
    row.update(overrides)

    return row


def test_eva1_shows_projects_and_alerts(client, monkeypatch):
    stub_eva1(monkeypatch, [eva_row()])

    response = client.get("/operativa/eva-3/")
    html = response.content.decode()

    assert response.status_code == 200
    assert response.context["eva"].total_projects == 1
    assert "AER.001" in html
    assert 'href="/proyectos/AER.001/"' in html
    assert "Laura Vega" in html
    assert "20/10/26" in html
    assert 'class="bd bad"' in html
    assert "Promedio de Renovaci&oacute;n" in html
    assert "Avance promedio de los proyectos" in html


def test_eva1_without_projects_and_with_error(client, monkeypatch):
    stub_eva1(monkeypatch, error="Falta configurar el dashboard.")

    html = client.get("/operativa/eva-3/").content.decode()

    assert "No se pudo leer Google Sheets" in html
    assert "No hay proyectos AER o T&amp;M en progreso." in html


def test_eva1_requires_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    assert client.get("/operativa/eva-3/").status_code == 302


def test_eva2_shows_stages_and_pivots(client, monkeypatch):
    row = {
        "deliveryManager": "Laura Vega",
        "idProyecto": "AMK.008_S4",
        "servicio": "RAAS",
        "nombre": "Alertas",
        "status": "Deployment",
        "fechaInicio": "2026-08-28T00:00:00",
        "fechaFin": "2026-10-13T00:00:00",
        "desviacionDias": 1,
        "budget": 141,
        "burn": 167.59,
        "etc": -26.59,
        "avance": 118.8,
        "wi": {"development": {"total": 56, "cerrados": 50, "pendientes": 6}},
        "etapas": {"development": {"cerrada": True}},
        "riesgos": ["R1"],
    }
    load = Eva2Load(view=build_eva2_view([row]), error="")
    monkeypatch.setattr(
        "apps.portal.views.load_eva2", lambda *args, **kwargs: load
    )

    response = client.get("/operativa/eva-2/")
    html = response.content.decode()

    assert response.status_code == 200
    assert response.context["eva"].total_projects == 1
    assert "AMK.008_S4" in html
    assert 'href="/proyectos/AMK.008_S4/"' in html
    assert "RaaS" in html
    assert "<span class=pd>6</span>" in html
    assert 'class="bd bad"' in html


def test_eva2_with_error_and_login(client, monkeypatch, settings):
    load = Eva2Load(view=build_eva2_view([]), error="Azure no responde.")
    monkeypatch.setattr(
        "apps.portal.views.load_eva2", lambda *args, **kwargs: load
    )

    html = client.get("/operativa/eva-2/").content.decode()

    assert "Azure no responde." in html
    assert "No hay proyectos IXB o RaaS vigentes." in html

    settings.PORTAL_LOGIN_REQUIRED = True

    assert client.get("/operativa/eva-2/").status_code == 302


def test_account_page_and_api_list_its_projects(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    page = client.get("/cuenta/clinica-sur/")
    api = client.get("/api/v1/screens/cuenta/", {"nombre": "Clinica Sur"})
    projects = api.json()["data"]["projects"]

    assert page.status_code == 200
    assert page.context["client"] == "Clinica Sur"
    assert 'href="/operativa/"' in page.content.decode()
    assert "Portal Pacientes" in [p["name"] for p in projects]
    flagged = [p["id"] for p in projects if p["exceeded"] or p["late"]]
    assert flagged == ["2"]


def test_unknown_account_is_404_or_goes_back_when_data_fails(
    client,
    monkeypatch,
):
    stub_portfolio(monkeypatch, portfolio())

    assert client.get("/cuenta/nadie/").status_code == 404

    stub_portfolio(monkeypatch, error="Falta configurar el dashboard.")
    response = client.get("/cuenta/acme/")

    assert response.status_code == 302
    assert response.url == "/operativa/"


def test_account_page_requires_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    assert client.get("/cuenta/acme/").status_code == 302


def stub_capacity(monkeypatch, data=None, error=""):
    calls = []

    def source(month, jornada=8):
        calls.append((month, jornada))
        return {
            "ok": not bool(error),
            "mes": month,
            "error": error,
            **(data or {}),
        }

    monkeypatch.setattr(
        "apps.portal.services.clockify_capacity.capacity_report", source
    )
    return calls


def capacity_data():
    return {"summary": {"source": "clockify"}, "projects": [], "people": []}


def test_capacity_page_is_a_clockify_shell_without_source_reads(
    client, monkeypatch
):
    calls = stub_capacity(monkeypatch, capacity_data())
    response = client.get("/operativa/capacidad-instalada/?mes=2026-10")
    assert response.status_code == 200
    assert calls == []
    assert "pages/capacity_daily/main.js" in response.content.decode()
    assert "Bandas/rol + Clockify + Summary" in response.content.decode()


def test_capacity_missing_month_csv_is_unavailable(client, monkeypatch):
    stub_capacity(monkeypatch, error="Mes de Clockify pendiente.")
    response = client.get(
        "/operativa/capacidad-instalada/exportar/?mes=2026-10"
    )
    assert response.status_code == 503
    assert "Mes de Clockify pendiente." in response.content.decode()


def test_capacity_pages_require_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    for path in (
        "/operativa/capacidad-instalada/",
        "/operativa/capacidad-instalada/exportar/",
    ):
        assert client.get(path).status_code == 302


def stub_project(monkeypatch, data=None, error=""):
    load = ProjectDashboardLoad(data=data or {}, error=error)
    monkeypatch.setattr(
        "apps.portal.views.load_project_dashboard",
        lambda project_id: load,
    )


def test_project_page_shows_real_numbers_and_decision(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    stub_project(
        monkeypatch,
        {
            "proyecto": {"fechaFinEstimada": "2026-10-28T00:00:00.000Z"},
            "riesgosCriticos": [
                {"descripcion": "Sin acceso", "impacto": "Alto"},
            ],
        },
    )

    response = client.get("/proyecto/3/")
    html = response.content.decode()

    assert response.status_code == 200
    assert response.context["page"].name == "HIS"
    assert "Requiere decisión de dirección" in html
    assert "Sin acceso" in html
    assert "28/10/2026" in html
    assert 'href="/cuenta/acme/"' in html


def test_project_page_without_detail_shows_notice(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    stub_project(monkeypatch, error="Sin Clockify.")

    html = client.get("/proyecto/1/").content.decode()

    assert "Sin Clockify." in html
    assert "Sin riesgos abiertos." in html


def test_unknown_project_is_404_or_goes_back_when_data_fails(
    client,
    monkeypatch,
):
    stub_portfolio(monkeypatch, portfolio())

    assert client.get("/proyecto/nadie/").status_code == 404

    stub_portfolio(monkeypatch, error="Falta configurar el dashboard.")

    assert client.get("/proyecto/1/").url == "/operativa/"


def test_project_page_requires_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    assert client.get("/proyecto/1/").status_code == 302


def test_executive_ranking_sections_are_rendered(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    html = client.get("/").content.decode()

    assert 'id="healthy-financial-accounts"' in html
    assert 'href="/ejecutiva/cuentas/"' in html
    assert 'id="unhealthy-financial-accounts"' in html


def stub_history(monkeypatch, history=None, error=""):
    from apps.portal.services.kpi_history import build_kpi_history
    from apps.portal.services.kpi_history_loader import KpiHistoryLoad
    from tests.portal.test_kpi_history import NOW, sources

    load = KpiHistoryLoad(
        history=history
        or (None if error else build_kpi_history(sources(), NOW, 2026)),
        error=error,
    )
    monkeypatch.setattr(
        "apps.portal.views.load_kpi_history", lambda *args: load
    )


def test_kpis_page_requires_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    assert client.get("/operativa/kpis-delivery-managers/").status_code == 302


def test_operational_eva_cards_use_real_numbers(monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    load = Eva1Load(view=build_eva1_view([eva_row(avance=40)]), error="")
    monkeypatch.setattr(
        "apps.portal.views.load_eva1", lambda *args, **kwargs: load
    )

    context = operativa_block({"bloque": "eva3"})

    assert context["eva3_card"].total_projects == 1
    assert context["eva3_card"].time_cost.cost_percent == 40.0
    assert context["eva2_card"].available is True


def facturable_gse(*rows):
    areas = {}

    for person, area, _service, _hours in rows:
        areas.setdefault(area, set()).add(person)

    return {
        "ok": True,
        "areas": [
            {
                "area": area,
                "recursos": len(people),
                "personas": [{"nombre": name} for name in sorted(people)],
            }
            for area, people in areas.items()
        ],
        "detalle": [
            {
                "recurso": person,
                "area": area,
                "servicio": service,
                "horas": hours,
                "categorias": ["Facturable"],
            }
            for person, area, service, hours in rows
        ],
    }


def stub_facturability(monkeypatch):
    january = facturable_gse(("Ana", "DEV", "AER", 84))
    monkeypatch.setattr(
        "apps.portal.views.load_month_sources",
        lambda month: MonthSources(month=month, gse=january),
    )
    monkeypatch.setattr(
        "apps.portal.views.load_year_sources",
        lambda month: [
            MonthSources(month="2026-01", gse=january),
            MonthSources(month="2026-02", error="GSE: sin base"),
        ],
    )


def test_facturability_pages(client, monkeypatch):
    stub_facturability(monkeypatch)

    general = client.get("/operativa/facturabilidad/?mes=2026-02")
    specialty = client.get("/operativa/facturabilidad/especialidad/")
    resource = client.get("/operativa/facturabilidad/recurso/")

    assert general.status_code == 200
    assert general.context["first"].fixed_percent == 50.0
    assert general.context["selected"].error == "GSE: sin base"
    assert "Meses sin datos completos" in general.content.decode()
    assert specialty.context["specialties"][0].name == "Dev"
    assert specialty.context["headcount"] == 1
    assert resource.context["rows"][0].percents == (50.0, None)
    assert resource.context["workdays"] == [21, 19]
    assert [option.label for option in general.context["role_options"]] == [
        "DEV",
    ]
    assert "Facturabilidad por recurso" in resource.content.decode()


def test_facturability_month_never_goes_past_today(client, monkeypatch):
    stub_facturability(monkeypatch)

    response = client.get("/operativa/facturabilidad/especialidad/?mes=2999-12")

    assert response.context["month"] < "2999-12"


def test_facturability_loads_every_month_with_only_operational_areas(
    client,
    monkeypatch,
):
    months = [f"2026-{number:02d}" for number in range(1, 9)]
    keys = [f"{FACTURABILITY_CACHE_PREFIX}{month}" for month in months]
    calls = []
    gse = facturable_gse(
        ("Ana", "DEV", "AER", 84),
        ("Eva", "QA", "IXB", 42),
        ("Dan", "DM", "AER", 100),
    )

    def read_gse(month):
        calls.append(month)
        return gse

    monkeypatch.setattr(
        "apps.portal.services.facturability_loader.read_gse_month",
        read_gse,
    )
    cache.delete_many(keys)
    try:
        response = client.get("/operativa/facturabilidad/?mes=2026-08")
        assert response.status_code == 200
        assert calls == months
        assert response.context["errors"] == []
        assert [item.month for item in response.context["months"]] == months
        for item in response.context["months"]:
            assert item.resources == 2
            assert item.fixed_hours == 84
            assert item.variable_hours == 42
        assert "sin personas vigentes" not in response.content.decode()
    finally:
        cache.delete_many(keys)


def test_facturability_requires_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    for path in (
        "/operativa/facturabilidad/",
        "/operativa/facturabilidad/especialidad/",
        "/operativa/facturabilidad/recurso/",
    ):
        assert client.get(path).status_code == 302


def test_investment_page_reads_accumulated_tags_not_monthly_gse(
    client, monkeypatch
):
    monkeypatch.setattr(
        "apps.portal.views.load_month_sources",
        lambda month: pytest.fail("El acumulado no consulta GSE mensual"),
    )
    monkeypatch.setattr(
        "apps.portal.views._operativa_investment",
        lambda *args: {
            "complete": True,
            "projects": 1,
            "records": [
                {
                    "resource": "Ana",
                    "project": "AER.1",
                    "category": "commercial",
                    "hours": 12,
                    "day": "2025-01-01",
                },
                {
                    "resource": "Ana",
                    "project": "AER.1",
                    "category": "operational",
                    "hours": 8,
                    "day": "2026-01-01",
                },
            ],
        },
    )
    monkeypatch.setattr(
        "core.sheets.factory.build_sheet_repository", lambda: None
    )
    monkeypatch.setattr(
        "apps.gse.services.roster.read_roster_sheet",
        lambda *args: SimpleNamespace(
            headers=["nombre"], role_column=1, data_rows=[["Ana", "DEV"]]
        ),
    )
    response = client.get("/operativa/inversion/?mes=1999-09")
    html = response.content.decode()
    assert response.status_code == 200
    assert response.context["investment"].totals.total == 20
    assert response.context["investment"].totals.operational == 8
    assert response.context["investment"].totals.commercial == 12
    assert response.context["month"] != "1999-09"
    assert "INV_OPERATIVA" in html and "INV_COMERCIAL" in html
    assert 'id="mes"' not in html


def test_operational_investment_cards_use_cache_only(monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    monkeypatch.setattr("apps.portal.views.peek_month_sources", lambda m: None)

    context = operativa_block({"actualizar": "1"})

    assert context["investment"]["loading"] is True

    cache.set(
        "portal:ops:investment:v6",
        {
            "complete": True,
            "totals": {"operational": 7, "commercial": 0},
        },
    )

    context = operativa_block({"actualizar": "1"})

    assert context["investment"]["totals"]["operational"] == 7


def test_missing_roster_months_show_one_note_at_the_end(client, monkeypatch):
    gse = {
        **facturable_gse(("Ana", "DEV", "AER", 84)),
        "plantillaAviso": "Bandas/rol no tiene banda.",
    }
    monkeypatch.setattr(
        "apps.portal.views.load_year_sources",
        lambda month: [
            MonthSources(month="2026-01", gse=gse),
            MonthSources(month="2026-02", gse=gse),
        ],
    )

    for path in (
        "/operativa/facturabilidad/?mes=2026-02",
        "/operativa/facturabilidad/recurso/?mes=2026-02",
    ):
        html = client.get(path).content.decode()

        assert html.count("Bandas/rol no trae banda para: Ene, Feb.") == 1
        assert html.index("Bandas/rol no trae banda") > html.index("<table")


def test_investment_requires_login_when_configured(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True

    assert client.get("/operativa/inversion/").status_code == 302


def test_operations_summary_data(monkeypatch):
    monkeypatch.setattr(
        views, "published_months", lambda *_: pytest.fail("Usó cierres de GSE")
    )
    gse = facturable_gse(("Ana", "DEV", "AER", 134.4))
    monkeypatch.setattr(views, "year_months", lambda month: ["2026-09"])
    monkeypatch.setattr(
        "apps.portal.services.capacity_range.installed_month_facturability",
        lambda month: views.build_month_facturability(month, gse),
    )

    summary = views.operations_summary_data()

    assert summary.gap == 10.0
    assert summary.selected.global_percent == 80
    assert summary.bars[-1].value_text == "80%"
    assert not summary.errors


def test_operational_page_is_a_shell_that_loads_its_data_apart(
    client, monkeypatch
):
    stub_portfolio(monkeypatch, portfolio())

    html = client.get("/operativa/").content.decode()

    assert 'id="ops-dashboard"' in html
    assert (
        'type="module" src="/static/app/scripts/pages/operativa/main.js' in html
    )
    assert 'href="/operativa/facturabilidad/"' in html
    assert 'href="/operativa/facturabilidad/especialidad/"' in html
    assert 'href="/operativa/facturabilidad/recurso/"' in html
    assert "Proyectos en ejecución" not in html  # los datos llegan por la API


def test_facturability_role_filter(client, monkeypatch):
    gse = facturable_gse(
        ("Ana", "DEV", "AER", 40),
        ("Dan", "DM", "AER", 60),
        ("Eva", "R&D", "AER", 80),
        ("Rosa", "ROC", "ROC", 32),
    )
    monkeypatch.setattr(
        "apps.portal.views.load_month_sources",
        lambda month: MonthSources(month=month, gse=gse),
    )

    default = client.get("/operativa/facturabilidad/especialidad/?mes=2026-07")
    chosen = client.get(
        "/operativa/facturabilidad/especialidad/",
        {"mes": "2026-07", "roles": "1", "rol": ["DEV", "DM", "R&D"]},
    )

    assert [row.name for row in default.context["specialties"]] == [
        "Dev",
        "Lab IA",
    ]
    assert default.context["selected"].fixed_hours == 120
    assert default.context["selected"].variable_hours == 0
    roc_option = next(
        option
        for option in default.context["role_options"]
        if option.key == "roc"
    )
    assert not roc_option.checked
    assert "Áreas mostradas" in default.content.decode()
    assert [row.name for row in chosen.context["specialties"]] == [
        "Dev",
        "Lab IA",
    ]
    assert chosen.context["selected"].fixed_hours == 120
    assert [r.label for r in chosen.context["role_options"]] == [
        "DEV",
        "R&D",
        "ROC",
    ]
    with_roc = client.get(
        "/operativa/facturabilidad/especialidad/",
        {"mes": "2026-07", "roles": "1", "rol": ["DEV", "ROC"]},
    )
    roc = next(
        row for row in with_roc.context["specialties"] if row.name == "ROC"
    )
    assert roc.headcount == 1
    assert roc.capacity > 0
    assert roc.variable_hours == 32
    assert with_roc.context["selected"].variable_hours == 32

    august = client.get("/operativa/facturabilidad/especialidad/?mes=2026-08")
    assert august.context["selected"].fixed_hours == 40
    lab = next(
        row for row in august.context["specialties"] if row.name == "Lab IA"
    )
    assert lab.capacity == lab.headcount == lab.fixed_hours == lab.free_fte == 0


def test_specialty_roc_excludes_historical_lab_hours(client, monkeypatch):
    gse = facturable_gse(
        ("Rosa", "ROC", "ROC", 32),
        ("Mariana Gonzalez Bejar", "R&D", "IXB", 60),
    )
    monkeypatch.setattr(
        "apps.portal.views.load_month_sources",
        lambda month: MonthSources(month=month, gse={**gse, "mes": month}),
    )
    response = client.get(
        "/operativa/facturabilidad/especialidad/",
        {
            "mes": "2026-07",
            "roles": "1",
            "rol": "ROC",
            "especialidad_desde": "2026-01",
            "especialidad_hasta": "2026-02",
        },
    )
    assert [row.name for row in response.context["specialties"]] == ["ROC"]
    assert response.context["selected"].variable_hours == 64
    assert all(
        set(month["roles"]) == {"ROC"}
        for month in response.context["specialty_chart_months"]
    )


def test_facturability_period_year_quarter_and_month(client, monkeypatch):
    january = facturable_gse(("Ana", "DEV", "AER", 84))
    monkeypatch.setattr(
        "apps.portal.views.load_month_sources",
        lambda month: MonthSources(month=month, gse=january),
    )
    monkeypatch.setattr(
        "apps.portal.views.load_year_sources",
        lambda month: [
            MonthSources(month=f"2026-{number:02d}", gse=january)
            for number in range(1, int(month[5:7]) + 1)
        ],
    )

    year = client.get("/operativa/facturabilidad/?periodo=anio&anio=2026")
    quarter = client.get(
        "/operativa/facturabilidad/?periodo=trimestre&anio=2026&trim=1"
    )
    month = client.get("/operativa/facturabilidad/?mes=2026-02")
    specialty = client.get(
        "/operativa/facturabilidad/especialidad/"
        "?periodo=trimestre&anio=2026&trim=1"
    )

    assert year.context["selected"].label == "2026"
    assert quarter.context["selected"].label == "T1 2026"
    assert quarter.context["selected"].capacity == 8 * (21 + 19 + 21)
    assert quarter.context["in_period"] == ("2026-01", "2026-02", "2026-03")
    assert len(quarter.context["months"]) == 3
    assert month.context["selected"].month == "2026-02"
    assert specialty.context["selected"].label == "T1 2026"
    assert specialty.context["specialties"][0].name == "Dev"
    assert specialty.context["specialties"][0].capacity == 8 * (21 + 19 + 21)
    assert 'id="period-filter"' in year.content.decode()


def test_kpis_page_shows_managers_and_totals(client, monkeypatch):
    monkeypatch.setattr(
        "apps.portal.views.load_portfolio",
        lambda: pytest.fail("Proyectos no se consulta para KPIs"),
    )
    from tests.portal.kpi_cut_support import stub_inventory

    stub_inventory(monkeypatch)

    response = client.get("/operativa/kpis-delivery-managers/?vista=anterior")
    html = response.content.decode()
    context = views.kpi_context(
        RequestFactory().get("/api/v1/screens/kpis-dm/")
    )

    assert response.status_code == 200
    assert context["kpis"].totals.total == 3
    assert "KPIs de Delivery Managers" in html
    assert "/static/app/scripts/pages/kpis_dm/main.js" in html
    assert context["kpis"].rows[0].slug == "ana"


def test_kpis_page_shows_monthly_and_quarterly_history(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    from tests.portal.kpi_cut_support import stub_inventory

    stub_inventory(monkeypatch)

    context = views.kpi_context(
        RequestFactory().get("/api/v1/screens/kpis-dm/?periodo=anio&anio=2026")
    )

    assert context["month_matrix"].headers[0] == "Ene"
    assert "Oct*" in context["month_matrix"].headers
    assert [row.name for row in context["month_matrix"].rows] == [
        "Ana",
        "Beto",
    ]
    assert context["quarter_matrix"].headers[0] == "T1"
    assert context["period"].label == "2026"


def test_kpis_chart_shows_the_year_with_the_period_highlighted(
    client, monkeypatch
):
    stub_portfolio(monkeypatch, portfolio())
    from tests.portal.kpi_cut_support import stub_inventory

    stub_inventory(monkeypatch)

    context = views.kpi_context(
        RequestFactory().get("/api/v1/screens/kpis-dm/?periodo=mes&mes=2026-08")
    )
    chart = context["chart"]

    assert len(chart["labels"]) == 12
    assert chart["labels"][-1] == "Dic"
    context = views.kpi_context(RequestFactory().get("/?corte=2026-02-15"))
    assert context["chart"] == chart


def test_kpis_page_explains_when_history_fails(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    stub_history(monkeypatch, error="Clockify no responde.")

    context = views.kpi_context(
        RequestFactory().get("/api/v1/screens/kpis-dm/")
    )
    assert "month_matrix" not in context
    assert context["history_error"] == "Clockify no responde."


def test_kpis_page_filters_a_closed_month_and_a_quarter(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())
    from tests.portal.kpi_cut_support import stub_inventory

    stub_inventory(monkeypatch)

    month = views.kpi_context(
        RequestFactory().get("/api/v1/screens/kpis-dm/?corte=2026-02-15")
    )
    quarter = views.kpi_context(
        RequestFactory().get("/api/v1/screens/kpis-dm/?corte=2026-03-31")
    )

    assert month["cut_is_current"] is False
    assert month["cut_label"] == "15/02/2026"
    assert month["kpis"].totals.total == 2
    assert len(month["month_matrix"].headers) == 12
    assert month["month_matrix"] == quarter["month_matrix"]
    assert len(quarter["quarter_matrix"].headers) == 4
    assert quarter["cut_label"] == "31/03/2026"


def test_account_page_serves_the_modular_template(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    response = client.get("/cuenta/clinica-sur/")
    html = response.content.decode()

    assert response.status_code == 200
    assert "pages/account.html" in [t.name for t in response.templates]
    assert 'data-client="Clinica Sur"' in html
    assert 'href="/operativa/"' in html


def test_delivery_manager_page_lists_real_projects(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    response = client.get(
        "/api/v1/screens/delivery-managers/alberto/?bloque=inv"
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["name"] == "Alberto"
    assert any(row["name"] == "Portal Pacientes" for row in data["rows"])
    assert any(
        row["detail"] == "Presupuesto usado: 125%" for row in data["rows"]
    )
    assert data["rows"][0]["detail"] == "12 días de vencido"


def test_unknown_delivery_manager_is_404(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    assert (
        client.get(
            "/api/v1/screens/delivery-managers/nadie/?bloque=inv"
        ).status_code
        == 404
    )


def test_delivery_manager_api_without_data_reports_upstream_error(
    client,
    monkeypatch,
):
    stub_portfolio(monkeypatch, error="Falta configurar el dashboard.")

    response = client.get(
        "/api/v1/screens/delivery-managers/alberto/?bloque=inv"
    )

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "upstream"


def test_manager_page_links_to_the_account(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    manager = client.get(
        "/api/v1/screens/delivery-managers/alberto/?bloque=inv"
    ).json()["data"]
    assert any(row["account_slug"] == "clinica-sur" for row in manager["rows"])


def test_other_pages_link_to_the_project(client, monkeypatch):
    stub_portfolio(monkeypatch, portfolio())

    manager = client.get(
        "/api/v1/screens/delivery-managers/alberto/?bloque=inv"
    ).json()["data"]

    assert any(row["project_id"] == "3" for row in manager["rows"])


def test_manager_detail_keeps_time_cost(client, monkeypatch):
    stub_portfolio(
        monkeypatch,
        [
            make_project(project_id="1", delay_days=4, progress_percent=40),
            make_project(project_id="2", delay_days=0, progress_percent=80),
        ],
    )

    from apps.access.scope import AccessScope

    base, _, _ = views.dm_state("laura-vega", "inv", AccessScope.everything())
    assert base["detail"].time_cost.time_days == 2
    assert base["detail"].time_cost.cost_percent == 60

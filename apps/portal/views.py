"""Pantallas Ejecutiva, Operativa y Comercial."""

import hashlib
from dataclasses import replace
from typing import Any

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods

from apps.access.checks import require_capability, resolve, scope_for
from apps.access.scope import AccessScope
from apps.portal.schemas import (
    CapacityFilters,
    InvestmentView,
    Period,
    RoleOption,
)
from apps.portal.services.account import find_account
from apps.portal.services.account_options import account_names
from apps.portal.services.capacity import (
    normalize_month,
    parse_workday_hours,
)
from apps.portal.services.closed_aer_burn import fill_closed_burn
from apps.portal.services.eva_loader import (
    build_eva1_card,
    load_eva1,
    load_eva2,
)
from apps.portal.services.executive_period import (
    current as executive_period,
)
from apps.portal.services.executive_period import (
    period_view,
)
from apps.portal.services.executive_period import (
    query_string as executive_query_string,
)
from apps.portal.services.facturability import (
    build_month_facturability as build_month_facturability,
)
from apps.portal.services.facturability import (
    build_resources as build_resources,
)
from apps.portal.services.facturability import (
    build_specialties as build_specialties,
)
from apps.portal.services.facturability import (
    combine_months,
    default_role_keys,
    display_role,
    list_roles,
    merge_specialties,
    person_month_hours,
    role_key,
    team_averages,
)
from apps.portal.services.facturability_closes import (
    GENERAL,
    LAB_KEYS,
    LAB_START,
    QUARTER_HOURS,
    SPECIALTY,
    aggregate_specialties,
    general_metric,
    parse_specialty_range,
    published_months,
    specialty_rows,
    specialty_selected,
    specialty_total,
    specialty_zero_lab,
)
from apps.portal.services.facturability_comparison import (
    aer_registered_comparison,
)
from apps.portal.services.facturability_loader import (
    MonthSources,
    load_month_sources,
    peek_month_sources,
    year_months,
)
from apps.portal.services.facturability_loader import (
    load_year_sources as load_year_sources,
)
from apps.portal.services.filters import (
    filter_projects,
    list_clients,
    list_services,
)
from apps.portal.services.holidays import count_business_days
from apps.portal.services.investment import build_investment_view
from apps.portal.services.kpi_dm_store import load_kpi_history
from apps.portal.services.manager_detail import (
    build_manager_detail,
    find_manager,
)
from apps.portal.services.operations_live import eva_insights, renewal_insights
from apps.portal.services.operations_summary import (
    build_operations_summary,
)
from apps.portal.services.period_filter import (
    KIND_QUARTER,
    KIND_YEAR,
    MONTHS_PER_QUARTER,
    build_picker,
    parse_period,
)
from apps.portal.services.periods import current_quarter
from apps.portal.services.portfolio_loader import (
    PortfolioLoad,
)
from apps.portal.services.portfolio_loader import (
    load_portfolio as load_portfolio,  # pages.cuenta lo llama por aqui
)
from apps.portal.services.portfolio_summary import (
    build_donut_segments,
    summarize_delivery_managers,
    summarize_portfolio,
)
from apps.portal.services.project_loader import load_project_dashboard
from apps.portal.services.project_page import build_project_page
from apps.portal.services.return_navigation import return_context
from apps.portal.services.slugs import build_slug
from apps.portal.services.time_cost import average

"""BKD.120.010 - Vistas del portal
Reemplazan la portada anterior. Leen datos reales cuando existen y
marcan como "Ejemplo" lo que todavia no tiene fuente conectada.
"""


def _needs_login(request: HttpRequest) -> bool:
    """Indica si hay que mandar al usuario a iniciar sesion."""
    return bool(
        settings.PORTAL_LOGIN_REQUIRED and not request.user.is_authenticated,
    )


def _base_context(load: PortfolioLoad) -> dict[str, Any]:
    """Datos que comparten las tres pantallas."""
    return {
        "loaded_at": load.loaded_at,
        "error": load.error,
        "period": current_quarter(load.loaded_at.date()),
    }


def ejecutiva(request: HttpRequest) -> HttpResponse:
    """Entrada de precarga de Business Overview: sirve la pagina vigente.

    warm_cache y la preparacion del corte la llaman; el contenido, los
    permisos y el periodo son los de pages.executive.
    """
    from apps.portal import pages

    return pages.executive(request)


@require_http_methods(["GET", "POST"])
@period_view
@require_capability("view_executive", whole_portfolio=True)
def actualizacion_ejecutiva(request: HttpRequest) -> HttpResponse:
    """Starts or checks an executive refresh without waiting for sources."""
    from django.http import JsonResponse

    from apps.portal.services.executive_refresh import (
        refresh_status,
        request_refresh,
    )

    if _needs_login(request):
        return JsonResponse({"error": "Inicia sesion"}, status=401)
    status = (
        request_refresh(force=True)
        if request.method == "POST"
        else refresh_status()
    )
    from apps.portal.services.executive_operations import (
        cached_operations_snapshot,
    )
    from apps.portal.services.financial_cache import cached_financial_snapshot

    snapshot = cached_financial_snapshot()
    status = {
        **status,
        "has_financial_cut": bool(snapshot.get("loaded_at")),
        "has_commercial_cut": bool(snapshot.get("commercial")),
        "has_operations_cut": (
            cached_operations_snapshot().get("projects") is not None
        ),
    }
    response = JsonResponse(status)
    response["Cache-Control"] = "no-store"
    return response


def _ops_project_ids(request: Any) -> set[str]:
    return {
        value.strip().casefold()
        for value in request.GET.get("proyectos", "").split(",")
        if value.strip()
    }


def _ops_select_projects(request, projects):
    selected = _ops_project_ids(request)
    return [
        p
        for p in projects
        if not selected or p.project_id.casefold() in selected
    ]


def _operativa_key(request: Any) -> str:
    filters = "|".join(request.GET.get(k, "") for k in ("servicio", "cuenta"))
    filters += "|" + ",".join(sorted(_ops_project_ids(request)))
    scope = scope_for(request)
    if not scope.unrestricted:
        # Cada alcance tiene su propio corte: nunca se comparte con otro.
        filters += "|" + scope.signature()
    return (
        "portal:operativa:snapshot:v26:"
        + timezone.localdate().isoformat()
        + ":"
        + hashlib.sha256(filters.encode()).hexdigest()
    )


_OPS_BLOCKS = ("base", "eva3", "inversion", "capacidad", "eva4")
_OPS_FRESH_SECONDS = 300


def _operativa_fresh_key(request: Any, block: str) -> str:
    """Separa la vigencia de cada bloque del corte guardado."""
    return (
        _operativa_key(request)
        + ":fresh:"
        + block
        + (":v2" if block == "eva4" else "")
    )


def _operativa_is_fresh(request: Any) -> bool:
    """Solo omite la actualizacion cuando todos los bloques estan vigentes."""
    from apps.portal.services.operational_pages import storage

    cache = storage()
    keys = [_operativa_fresh_key(request, block) for block in _OPS_BLOCKS]
    markers = cache.get_many(keys)
    return all(markers.get(key) for key in keys)


def _operations_summary_key(team: str = "") -> str:
    """Identifica el resumen por el mes en curso."""
    return (
        "portal:ops:summary-data:v7:"
        + timezone.localdate().isoformat()
        + (":ROC" if team == "ROC" else "")
    )


def _scope_operativa_investment(request: Any, context: dict[str, Any]) -> None:
    """Limit displayed investment to the projects in the filtered portfolio."""
    if scope_for(request).unrestricted and not any(
        request.GET.get(key, "").strip()
        for key in ("servicio", "cuenta", "proyectos")
    ):
        return
    investment = context.get("investment")
    if not investment or not investment.get("complete"):
        return
    if "population" in investment:
        from types import SimpleNamespace

        selected = filter_projects(
            _in_scope(
                request,
                [SimpleNamespace(**p) for p in investment["population"]],
            ),
            request.GET.get("servicio", "").strip(),
            request.GET.get("cuenta", "").strip(),
        )
        project_ids = {
            p.project_id for p in _ops_select_projects(request, selected)
        }
    else:
        project_ids = {
            pid
            for manager in context.get("managers", ())
            for pid in manager.project_ids
        }
    by_project = investment.get("by_project", {})
    context["investment"] = {
        **investment,
        **(
            {
                "population": [
                    p
                    for p in investment["population"]
                    if p["project_id"] in project_ids
                ]
            }
            if "population" in investment
            else {}
        ),
        "by_project": {
            pid: row for pid, row in by_project.items() if pid in project_ids
        },
        "records": [
            row
            for row in investment.get("records", [])
            if row["project"] in project_ids
        ],
        "totals": {
            category: sum(
                by_project[pid].get(category, 0)
                for pid in project_ids
                if pid in by_project
            )
            for category in ("operational", "commercial")
        },
    }


def _in_scope(request: Any, projects: Any) -> list[Any]:
    """Los proyectos que la persona de la peticion puede ver."""
    return scope_for(request).filter_projects(
        projects, lambda p: p.project_id, lambda p: p.client
    )


def _account_options(request: Any, fallback: Any) -> list[str]:
    """Cuentas del selector: el catalogo financiero, solo las permitidas."""
    return scope_for(request).filter_accounts(account_names(fallback))


def _scoped_eva4(request: Any) -> dict[str, Any]:
    """Corte de EVA-04 con solo lo que el alcance permite."""
    from apps.portal.services import eva4

    return eva4.restrict(
        eva4.cached_eva4(), scope_for(request), timezone.localdate()
    )


def _cached_capacity(previous: Any = None) -> dict[str, Any]:
    """Recupera el mes actual sin consultar fuentes ni recalcular."""
    from apps.portal.services.operational_pages import storage

    cache = storage()
    month = timezone.localdate().strftime("%Y-%m")
    candidates = [
        cache.get("portal:ops:capacity:v12"),
        cache.get("portal:team-capacity:v3:" + month),
        previous,
    ]
    for item in candidates:
        if (
            isinstance(item, dict)
            and item.get("month") == month
            and not item.get("loading")
            and not item.get("error")
            and item.get("available") is not None
            and not item.get("pending")
        ):
            return dict(item)
    for item in candidates:
        if (
            isinstance(item, dict)
            and item.get("month") == month
            and item.get("error")
        ):
            return {**item, "loading": False}
    return {"month": month, "loading": True}


def _operativa_snapshot(request: Any) -> dict[str, Any] | None:
    """Compone bloques independientes sin perder respuestas paralelas."""
    from apps.portal.services import operational_pages, operational_results

    if operational_results.enabled() and not operational_pages.active():
        return operational_pages.snapshot(request)
    cache = operational_pages.storage()
    key = _operativa_key(request)
    saved = cache.get(key)
    if saved is None:
        return None
    context = dict(saved)
    keys = [key + ":block:" + block for block in _OPS_BLOCKS[1:]]
    patches = cache.get_many(keys)
    for block_key in keys:
        context.update(patches.get(block_key, {}))
    context["capacity_live"] = _cached_capacity(context.get("capacity_live"))
    context["eva4"] = _scoped_eva4(request)
    context["clients"] = scope_for(request).filter_accounts(
        context.get("clients", ())
    )
    _scope_operativa_investment(request, context)
    return context


def operativa_context(request: Any) -> dict[str, Any]:
    """Corte guardado de Operativa; la plantilla y la API lo comparten."""
    from apps.portal.services import operational_pages, operational_results

    if operational_results.enabled():
        return operational_pages.context(request)
    context = _operativa_snapshot(request)
    if context is None:
        from apps.portal.schemas import EvaCard

        summary = summarize_portfolio([])
        context = {
            "active": "operativa",
            "period": current_quarter(timezone.localdate()),
            "summary": summary,
            "health": summary.health,
            "donut": build_donut_segments(summary.health),
            "loading": True,
            "consumption_pending": True,
            "eva1_card": EvaCard(available=False),
            "eva2_card": EvaCard(available=False),
            "eva3_card": EvaCard(available=False),
            "investment": {"complete": False, "loading": True},
            "capacity_live": _cached_capacity(),
            "selected_service": request.GET.get("servicio", ""),
            "selected_client": request.GET.get("cuenta", ""),
        }
    context = dict(context)
    context["clients"] = scope_for(request).filter_accounts(
        context.get("clients", ())
    )
    context["eva4"] = _scoped_eva4(request)
    context["pending_blocks"] = ",".join(
        block
        for block in _OPS_BLOCKS
        if not cache.get(_operativa_fresh_key(request, block))
    )
    context["async_operativa"] = not (
        context.get("loaded_at") and _operativa_is_fresh(request)
    )
    summary_key = _operations_summary_key(
        "ROC" if request.GET.get("servicio") == "ROC" else ""
    )
    context["operations_summary"] = cache.get(summary_key)
    context["summary_fresh"] = bool(
        context["operations_summary"] and cache.get(summary_key + ":fresh")
    )
    return context


def _operativa_block_error(context: dict[str, Any], block: str) -> str:
    """Describe una carga incompleta sin reemplazar el corte disponible."""
    if block == "inversion":
        investment = context["investment"]
        if not investment.get("complete"):
            return str(investment.get("error") or "Inversión no disponible.")
    elif block == "capacidad":
        capacity = context["capacity_live"]
        if capacity.get("error") or capacity.get("pending"):
            return str(
                capacity.get("error")
                or "Capacidad con asignaciones pendientes."
            )
    return ""


def _operativa_investment(ixb: Any, aer: Any) -> dict[str, Any]:
    """Tags de EVA 1 vigente y EVA 3; ixb queda por compatibilidad interna."""
    from apps.portal.services.eva_inventory_view import load_inventory_eva
    from apps.portal.services.operational_sources import tagged_investment
    from core.exceptions import DashboardError

    if aer.error:
        return {"complete": False, "error": aer.error}
    try:
        inventory = load_inventory_eva(timezone.localdate())
    except DashboardError as error:
        return {"complete": False, "error": error.build_message()}
    if not inventory.get("extraction"):
        return {
            "complete": False,
            "error": inventory.get("error")
            or "Inventario EVA 1 no disponible.",
        }
    # EVA 1 vigente usa Summary; EVA 3 conserva MPB AER/T&M.
    return tagged_investment([*inventory["eva"].projects, *aer.view.projects])


def operativa_block_context(request: Any) -> dict[str, Any]:
    """
    Muestra la pantalla Operativa con filtros de Servicio y Cuenta.

    Args:
        request: Peticion HTTP; acepta ?servicio= y ?cuenta=.

    Returns:
        El contexto con los indicadores y los Delivery Managers.
    """
    from apps.portal.schemas import EvaCard
    from apps.portal.services import operational_pages, operational_results

    if operational_results.enabled() and not operational_pages.active():
        return operational_pages.block(request)
    cache = operational_pages.storage()

    block = request.GET.get("bloque", "")
    saved = _operativa_snapshot(request)
    if block == "eva4":
        from apps.portal.services.eva4 import load_eva4

        result = load_eva4()
        context = dict(saved or {})
        context.update({"eva4": result, "refresh_block": block})
        if result.get("error"):
            context["block_error"] = result["error"]
        else:
            cache.set(_operativa_fresh_key(request, "eva4"), True, 300)
        return context
    if (
        saved
        and request.GET.get("actualizar") != "1"
        and cache.get(_operativa_fresh_key(request, block or "base"))
    ):
        return {**saved, "refresh_block": block}
    if saved and block in {"inversion", "capacidad", "eva3"}:
        from apps.portal.services.operational_sources import (
            legacy_capacity,
        )

        context = dict(saved)
        if block == "inversion":
            cached_investment = cache.get("portal:ops:investment:v6")
            if request.GET.get("actualizar") == "1" or not (
                cached_investment and cached_investment.get("complete")
            ):
                cached_investment = _operativa_investment(
                    None, load_eva1(enrich=False)
                )
                if cached_investment.get("complete"):
                    cache.set(
                        "portal:ops:investment:v6", cached_investment, 86400
                    )
            context["investment"] = cached_investment
        elif block == "capacidad":
            context["capacity_live"] = legacy_capacity(
                timezone.localdate().strftime("%Y-%m")
            )
        else:
            aer = load_eva1()
            ixb = load_eva2(current=True)
            if aer.error or ixb.error:
                return {
                    **saved,
                    "refresh_block": block,
                    "block_error": aer.error or ixb.error,
                }
            context["eva3_card"] = build_eva1_card(aer)
            context["eva3_insights"] = renewal_insights(aer.view.projects)
            from apps.portal.services.operational_sources import eva_projects

            population = filter_projects(
                _in_scope(request, eva_projects(ixb, aer)),
                request.GET.get("servicio", ""),
                request.GET.get("cuenta", ""),
            )
            population = _ops_select_projects(request, population)
            from apps.portal.services.portfolio_summary import (
                service_distribution,
            )

            context["service_distribution"] = service_distribution(population)
            context["portfolio_total"] = len(population)
            context["project_details"] = population
            context["managers"] = summarize_delivery_managers(population)
            context["summary"] = summarize_portfolio(population)
            context["health"] = context["summary"].health
            context["donut"] = build_donut_segments(context["health"])
            context["consumption_pending"] = False
            context["eva1_card"] = EvaCard(
                available=True,
                total_projects=ixb.view.total_projects,
                time_cost=ixb.view.time_cost,
            )
            context["eva2_card"] = context["eva1_card"]
            context["eva1_insights"] = eva_insights(ixb.view.projects)
        block_error = _operativa_block_error(context, block)
        if block_error:
            return {
                **(context if block == "capacidad" else saved),
                "refresh_block": block,
                "block_error": block_error,
            }
        if block == "inversion":
            cache.set("portal:ops:investment:v6", context["investment"], 86400)
        elif block == "capacidad":
            cache.set(
                "portal:ops:capacity:v12", context["capacity_live"], 86400
            )
        _scope_operativa_investment(request, context)
        changed = {
            "inversion": ("investment",),
            "capacidad": ("capacity_live",),
            "eva3": (
                "managers",
                "summary",
                "health",
                "donut",
                "eva3_card",
                "eva3_insights",
                "eva1_card",
                "eva1_insights",
                "eva2_card",
                "consumption_pending",
                "project_details",
                "service_distribution",
                "portfolio_total",
            ),
        }[block]
        cache.set(
            _operativa_key(request) + ":block:" + block,
            {key: context[key] for key in changed},
            86400,
        )
        latest = _operativa_snapshot(request) or context
        cache.set(_operativa_key(request), latest, 86400)
        cache.set(
            _operativa_fresh_key(request, block), True, _OPS_FRESH_SECONDS
        )
        return {**latest, "refresh_block": block}
    load = PortfolioLoad(projects=(), loaded_at=timezone.localtime(), error="")
    selected_service = request.GET.get("servicio", "").strip()
    selected_client = request.GET.get("cuenta", "").strip()
    from apps.portal.schemas import EvaCard
    from apps.portal.services.operational_sources import (
        eva_projects,
        legacy_capacity,
    )

    ixb = load_eva2(enrich=block == "eva3", current=True)
    aer = load_eva1(enrich=False)
    eva_population = _in_scope(request, eva_projects(ixb, aer))
    projects = filter_projects(
        eva_population,
        selected_service,
        selected_client,
    )
    project_options = [(p.project_id, p.name) for p in projects]
    projects = _ops_select_projects(request, projects)
    from apps.portal.services.portfolio_summary import service_distribution

    summary = summarize_portfolio(projects)
    context = _base_context(load)
    context.update(
        {
            "active": "operativa",
            "summary": summary,
            "service_distribution": service_distribution(projects),
            "portfolio_total": len(projects),
            "health": summary.health,
            "donut": build_donut_segments(summary.health),
            "managers": summarize_delivery_managers(projects),
            "services": list_services(eva_population),
            "clients": _account_options(request, list_clients(eva_population)),
            "selected_service": selected_service,
            "selected_client": selected_client,
            "project_options": project_options,
            "project_details": projects,
            "selected_projects": sorted(_ops_project_ids(request)),
            "has_projects": bool(projects),
            "eva1_insights": eva_insights(ixb.view.projects),
            "eva3_insights": renewal_insights(aer.view.projects),
            "eva1_card": EvaCard(
                available=not ixb.error,
                total_projects=ixb.view.total_projects,
                time_cost=ixb.view.time_cost,
            ),
            "eva3_card": build_eva1_card(aer),
            "eva2_card": EvaCard(
                available=not ixb.error,
                total_projects=ixb.view.total_projects,
                time_cost=ixb.view.time_cost,
            ),
            "investment": cache.get("portal:ops:investment:v6")
            or {"complete": False, "loading": True},
            "capacity_live": _cached_capacity(
                saved.get("capacity_live") if saved else None
            ),
            "source_errors": [e for e in (ixb.error, aer.error) if e],
            "portfolio_unavailable": bool(ixb.error and aer.error),
        },
    )

    block = request.GET.get("bloque", "")
    if block == "inversion":
        if request.GET.get("actualizar") == "1" or not context[
            "investment"
        ].get("complete"):
            context["investment"] = _operativa_investment(ixb, aer)
            if context["investment"].get("complete"):
                cache.set(
                    "portal:ops:investment:v6", context["investment"], 86400
                )
    elif block == "capacidad":
        context["capacity_live"] = legacy_capacity(
            timezone.localdate().strftime("%Y-%m")
        )
        cache.set("portal:ops:capacity:v12", context["capacity_live"], 86400)
    elif block == "eva3":
        aer = load_eva1()
        context["eva3_card"] = build_eva1_card(aer)
        projects = filter_projects(
            _in_scope(request, eva_projects(ixb, aer)),
            selected_service,
            selected_client,
        )
        projects = _ops_select_projects(request, projects)
        enriched = summarize_portfolio(projects)
        context.update(
            {
                "summary": enriched,
                "project_details": projects,
                "service_distribution": service_distribution(projects),
                "portfolio_total": len(projects),
                "health": enriched.health,
                "donut": build_donut_segments(enriched.health),
                "managers": summarize_delivery_managers(projects),
                "has_projects": bool(projects),
            }
        )
    if saved and not block:
        # Esta carga rapida no trae el consumo completo de EVA 3; se conserva
        # lo ya calculado con el para que la salud no cambie al refrescar.
        context.update(
            {
                key: saved[key]
                for key in (
                    "managers",
                    "project_details",
                    "summary",
                    "health",
                    "donut",
                    "eva3_card",
                )
                if key in saved
            }
        )
    context["loading"] = False
    context["consumption_pending"] = (
        saved.get("consumption_pending", False)
        if saved and not block
        else block != "eva3"
    )
    _scope_operativa_investment(request, context)
    if saved and (ixb.error or aer.error) and not block:
        return {
            **saved,
            "source_errors": context["source_errors"],
            "stale": True,
        }
    if ixb.error or aer.error:
        return {**context, "refresh_block": block}
    if block and _operativa_block_error(context, block):
        return {
            **context,
            "refresh_block": block,
            "block_error": _operativa_block_error(context, block),
        }
    cache.set(_operativa_key(request), context, 86400)
    cache.set(
        _operativa_fresh_key(request, block or "base"),
        True,
        _OPS_FRESH_SECONDS,
    )
    if not saved:
        cache.set(
            _operativa_fresh_key(request, "base"), True, _OPS_FRESH_SECONDS
        )
    return {**context, "refresh_block": block}


def comercial_response(request: HttpRequest, template: str) -> HttpResponse:
    """
    Arma Comercial (Backlog_Proyectos en USD) con la plantilla indicada.

    Args:
        request: Peticion HTTP.
        template: Plantilla que pinta el contexto.

    Returns:
        La pagina Comercial del diseno aprobado.
    """
    from apps.portal.services.commercial_view import (
        build_commercial_context,
        present_commercial_context,
    )

    key = "portal:commercial:context:v1:" + timezone.localdate().isoformat()
    filters = request.GET.copy()
    filters.pop("vista", None)  # elige la pantalla, no es un filtro
    refreshing = filters.pop("actualizar", None) == ["1"]
    cached = cache.get(key) if not filters else None
    if cached is not None and (not refreshing or cache.get(key + ":fresh")):
        return render(
            request,
            template,
            {
                **present_commercial_context(cached),
                "page_stale": not cache.get(key + ":fresh"),
            },
        )
    context = build_commercial_context(filters)
    if not filters and not context.get("error") and not context.get("fx_error"):
        cache.set(key, context, 86400)
        cache.set(key + ":fresh", True, 300)
    elif cached is not None:
        context = {**cached, "refresh_failed": True}
    return render(request, template, present_commercial_context(context))


@require_GET
@require_capability("view_commercial", whole_portfolio=True)
def comercial(request: HttpRequest) -> HttpResponse:
    """Entrada usada por la precarga, con plantilla vigente y mismos datos."""
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())
    return comercial_response(request, "pages/commercial.html")


_DM_SECONDS = 300


def _dm_key(slug: str, stage: str, scope: AccessScope | None = None) -> str:
    # Cada alcance limitado tiene su propio corte: nunca se comparte con otro.
    extra = ":" + scope.signature() if scope and not scope.unrestricted else ""
    return "portal:delivery_manager:v4:" + slug + extra + ":" + stage


class ManagerUnavailableError(Exception):
    """No se pudo leer el portafolio y no hay a quien mostrar."""


def _dm_base(slug: str, scope: AccessScope) -> dict[str, Any]:
    """Paso 1: proyectos y estados del Delivery Manager (sin Clockify)."""
    from apps.portal.services.operational_pages import storage
    from apps.portal.services.operational_sources import eva_projects

    cache = storage()

    ixb, aer = load_eva2(current=True), load_eva1()
    load = PortfolioLoad(
        projects=eva_projects(ixb, aer),
        loaded_at=timezone.localtime(),
        error=" \u00b7 ".join(e for e in (ixb.error, aer.error) if e),
    )
    visible = scope.filter_projects(
        load.projects, lambda p: p.project_id, lambda p: p.client
    )
    found = find_manager(visible, slug)

    if found is None:
        if load.error:
            raise ManagerUnavailableError(load.error)

        raise Http404("No existe ese Delivery Manager.")

    detail = build_manager_detail(*found)
    visible_ids = {p.project_id for p in found[1]}
    all_sources: list[Any] = list(ixb.view.projects)
    all_sources.extend(aer.view.projects)
    sources = {
        p.project_id: p
        for p in all_sources
        if p.manager == found[0] and p.project_id in visible_ids
    }
    base = _base_context(load)
    base.update(
        {
            "active": "operativa",
            "detail": detail,
            "dm_name": detail.name,
            "dm_initials": detail.initials,
            "manager_name": found[0],
            "sources": sources,
        }
    )
    if not load.error:
        cache.set(_dm_key(slug, "base", scope), base, _DM_SECONDS)

    return base


def _dm_investment(base: dict[str, Any]) -> dict[str, Any]:
    """Paso 2: inversion por etiquetas de Clockify y riesgos abiertos."""
    from apps.portal.services.operational_sources import (
        aer_open_risks,
        tagged_investment,
    )

    sources = base["sources"]
    risks = aer_open_risks(
        [
            pid
            for pid, source in sources.items()
            if not hasattr(source, "risk_titles")
        ]
    )
    investment = tagged_investment(
        list(sources.values()), include_suspended=True
    )

    return {"investment": investment, "risks": risks}


def dm_rows(base: dict[str, Any], extra: dict[str, Any] | None) -> list[Any]:
    """Arma las filas; inversion y riesgo llegan en el paso 2."""
    from dataclasses import asdict

    from apps.portal.services.operational_sources import remaining_days

    sources = base["sources"]
    investment: dict[str, Any] = (
        extra["investment"] if extra else {"complete": False}
    )
    risks: dict[str, Any] = extra["risks"] if extra else {}
    rows = []
    for row in base["detail"].rows:
        source = sources.get(row.project_id)
        if source is None:
            continue
        data = asdict(row)
        data["account_slug"] = build_slug(row.client)
        data.update(
            {
                "service": source.service,
                "fte": getattr(source, "fte", None),
                "start": source.start,
                "end": source.end,
                "budget": source.budget,
                "burn": source.burn,
                "etc_hours": source.etc,
                "progress_percent": source.progress,
                "renewal_days": remaining_days(source),
                "risk_label": len(source.risk_titles)
                if hasattr(source, "risk_titles")
                else risks.get(
                    row.project_id, "\u2026" if not extra else "No disponible"
                ),
            }
        )
        days = data["renewal_days"]
        if data["status_code"] in ("r", "a") and not (
            source.budget > 0
            and source.burn is not None
            and source.burn > source.budget
        ):
            data["detail"] = (
                f"{-days} d\u00edas de vencido"
                if days is not None and days < 0
                else "Pocos d\u00edas y horas restantes"
            )
        hours = investment.get("by_project", {}).get(row.project_id, {})
        data["investment_operational"] = (
            hours.get("operational") if investment.get("complete") else None
        )
        data["investment_commercial"] = (
            hours.get("commercial") if investment.get("complete") else None
        )
        rows.append(data)

    return rows


def dm_state(
    slug: str, stage: str, scope: AccessScope
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None]:
    """Lo calculado del Delivery Manager hasta el paso pedido.

    Con stage vacio solo lee lo guardado (la pagina abre al instante).

    Cada paso (base, inv, horas) se guarda por separado; pedir uno calcula la
    base si falta. Sin proyectos visibles para esta persona el DM no existe.

    Raises:
        Http404: Ningun proyecto visible tiene a ese Delivery Manager.
        ManagerUnavailableError: Las fuentes no respondieron.
    """
    from apps.portal.services import operational_pages, operational_results

    if operational_results.enabled() and not operational_pages.active():
        return operational_pages.manager_state(slug, stage, scope)
    cache = operational_pages.storage()
    from apps.portal.services.operational_sources import (
        manager_monthly_history,
    )

    base = cache.get(_dm_key(slug, "base", scope))
    if base is None and stage:
        base = _dm_base(slug, scope)
    extra = cache.get(_dm_key(slug, "inv", scope))
    hours = cache.get(_dm_key(slug, "horas", scope))
    if base is not None and stage == "inv" and extra is None:
        extra = _dm_investment(base)
        cache.set(_dm_key(slug, "inv", scope), extra, _DM_SECONDS)
    if base is not None and stage == "horas" and hours is None:
        hours = manager_monthly_history(
            base["manager_name"], list(base["sources"].values())
        )
        cache.set(_dm_key(slug, "horas", scope), hours, _DM_SECONDS)
    return base, extra, hours


def ensure_project_visible(request: HttpRequest, project_id: str) -> None:
    """404 si el proyecto es de una cuenta fuera del alcance de la persona.

    Con alcance total no consulta nada; con alcance limitado busca la cuenta
    del proyecto y, si no la encuentra, tampoco lo muestra.
    """
    scope = scope_for(request)
    if scope.unrestricted:
        return
    found = next(
        (p for p in load_portfolio().projects if p.project_id == project_id),
        None,
    )
    if found is None or not scope.allows_project(
        found.project_id, found.client
    ):
        raise Http404("No existe ese proyecto.")


@require_GET
@require_capability("view_operations")
def proyecto(request: HttpRequest, project_id: str) -> HttpResponse:
    """
    Muestra el detalle de un proyecto.

    Args:
        request: Peticion HTTP.
        project_id: ID del proyecto en la hoja Proyectos.

    Returns:
        La pagina del proyecto.

    Raises:
        Http404: Cuando el portafolio no tiene ese proyecto.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())
    ensure_project_visible(request, project_id)

    load = load_portfolio()
    project = next(
        (item for item in load.projects if item.project_id == project_id),
        None,
    )

    if project is None:
        if load.error:
            return redirect("portal:operativa")

        raise Http404("No existe ese proyecto.")

    detail = load_project_dashboard(project_id)
    context = _base_context(load)
    context.update(
        {
            "active": "operativa",
            "page": build_project_page(
                project,
                detail.data,
                timezone.localdate(),
            ),
            "detail_error": detail.error,
        },
    )

    return render_page(request, "pages/project.html", context)


def eva2_data() -> dict[str, Any]:
    """API IXB/RaaS: la misma población vigente que la pantalla EVA 1."""
    load = load_eva2(current=True)
    return {"error": load.error, "eva": load.view}


def eva3_data() -> dict[str, Any]:
    """EVA 3: proyectos AER y T&M por Delivery Manager."""
    load = load_eva1()
    return {
        "error": load.error,
        "eva": load.view,
        "renewal_average": average(p.renewal_days for p in load.view.projects),
        "renewal_projects": [
            p
            for p in load.view.projects
            if p.renewal_days is not None and p.renewal_days <= 30
        ],
        "fte_aer": sum(
            p.fte or 0 for p in load.view.projects if p.service.upper() == "AER"
        ),
        "fte_tym": sum(
            p.fte or 0
            for p in load.view.projects
            if p.service.upper() in {"TYM", "T&M"}
        ),
    }


def inversion_data(month: str) -> dict[str, Any]:
    """Acumulado de los proyectos activos EVA 1/3, igual que Operativa."""
    from apps.gse.services.cells import cell_at, norm, trimmed
    from apps.gse.services.roster import read_roster_sheet
    from apps.portal.services.investment import accumulated_investment_context
    from core.exceptions import DashboardError
    from core.sheets.factory import build_sheet_repository

    investment = _operativa_investment(None, load_eva1(enrich=False))
    if settings.PLANILLA_MASTER_SPREADSHEET_ID:
        from apps.portal.services.workforce_investment import classify

        investment, notice = classify(investment)
        return {
            **accumulated_investment_context(investment, timezone.localdate()),
            "investment_role_notice": notice,
            "investment_specialty_source": (
                "Planilla Máster (referencia actual)"
            ),
        }
    roles = {}
    role_notice = ""
    try:
        roster = read_roster_sheet(
            build_sheet_repository(), "Bandas/rol requiere Nombre y ROL."
        )
        for row in roster.data_rows:
            roles[norm(cell_at(row, roster.headers.index("nombre")))] = trimmed(
                cell_at(row, roster.role_column)
            )
    except DashboardError:
        role_notice = (
            "Especialidades no disponibles; las horas se conservan "
            "como Sin especialidad."
        )
    return {
        **accumulated_investment_context(
            investment, timezone.localdate(), roles
        ),
        "investment_role_notice": role_notice,
    }


def capacidad_data(request: HttpRequest) -> dict[str, Any]:
    """Mismo corte completo de Clockify que la tarjeta y el detalle diario."""
    from apps.portal.services.clockify_capacity import capacity_report

    filters = _read_capacity_filters(request)
    return capacity_report(filters.month, filters.workday_hours)


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def eva1(request: HttpRequest) -> HttpResponse:
    """
    Muestra EVA 1: proyectos IXB y RaaS por Delivery Manager.

    Args:
        request: Peticion HTTP.

    Returns:
        La pagina EVA 1 con los datos de la historico, Clockify y Azure DevOps.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    from apps.portal.services.eva1_screen import build_eva1_screen
    from apps.portal.services.eva_cut import read_cut

    cut = timezone.localdate()
    raw_cut = request.GET.get("corte", "")
    if raw_cut:
        try:
            cut = read_cut(raw_cut)
        except ValueError:
            return HttpResponse(
                "Fecha de corte inválida: usa un día no futuro (AAAA-MM-DD).",
                status=400,
            )
    screen = build_eva1_screen(
        cut, request.GET.get("manager", ""), request.GET.get("service", "")
    )
    stamp = screen["eva_source_stamp"]

    return render_page(
        request,
        "pages/eva1.html",
        {
            "active": "operativa",
            "loaded_at": timezone.localtime(stamp)
            if stamp
            else timezone.localtime(),
            **screen,
            "eva_cut": cut.isoformat(),
            "eva_today": timezone.localdate().isoformat(),
            "eva_reconstructed": bool(raw_cut),
        },
    )


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def eva2(request: HttpRequest) -> HttpResponse:
    """
    Muestra EVA 2: proyectos IXB y RaaS con su avance en Azure DevOps.

    Args:
        request: Peticion HTTP.

    Returns:
        La pagina EVA 2 con el resumen IXB/RaaS.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    return render_page(
        request,
        "pages/eva2.html",
        {
            "active": "operativa",
            "loaded_at": timezone.localtime(),
            **eva2_data(),
        },
    )


@require_GET
@ensure_csrf_cookie
@require_capability("view_operations", whole_portfolio=True)
def eva3(request: HttpRequest) -> HttpResponse:
    """
    Muestra EVA 3: proyectos AER y T&M por Delivery Manager.

    Args:
        request: Peticion HTTP.

    Returns:
        La pagina EVA 3 con los datos de la hoja MPB.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    return render_page(
        request,
        "pages/eva3.html",
        {
            "active": "operativa",
            "loaded_at": timezone.localtime(),
            **eva3_data(),
        },
    )


def _read_capacity_filters(request: HttpRequest) -> CapacityFilters:
    """Lee mes, jornada y filtros de la direccion web."""
    return CapacityFilters(
        month=normalize_month(
            request.GET.get("mes", ""),
            timezone.localdate(),
        ),
        workday_hours=parse_workday_hours(request.GET.get("jornada", "")),
        search=request.GET.get("buscar", "").strip(),
        technology=request.GET.get("tecnologia", ""),
        concept=request.GET.get("concepto", ""),
    )


@require_GET
@ensure_csrf_cookie
@require_capability("view_operations", whole_portfolio=True)
def facturabilidad_area(request: HttpRequest) -> HttpResponse:
    """Muestra GSE con la plantilla modular y el contexto original."""
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())
    period = _period(request)
    return render_page(
        request,
        "pages/billability_area.html",
        {
            "active": "operativa",
            "area_year": period.end_month[:4],
            **_period_context(request, period),
        },
    )


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def capacidad_instalada(request: HttpRequest) -> HttpResponse:
    """
    Muestra las asignaciones y la capacidad base de un mes.

    Args:
        request: Peticion HTTP con mes, jornada y filtros opcionales.

    Returns:
        La pagina de Capacidad instalada.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    return render_page(
        request, "pages/capacity_daily.html", {"active": "operativa"}
    )


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def capacidad_instalada_csv(request: HttpRequest) -> HttpResponse:
    """
    Descarga en CSV las asignaciones que muestra la pantalla.

    Args:
        request: Peticion HTTP con los mismos filtros de la pantalla.

    Returns:
        El archivo CSV (con BOM para abrirlo bien en Excel).
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    import csv
    import io

    from apps.portal.services.clockify_capacity import (
        capacity_report,
        month_entries,
    )

    filters = _read_capacity_filters(request)
    report = capacity_report(filters.month, filters.workday_hours)
    if not report["ok"]:
        return HttpResponse(
            report["error"], status=503, content_type="text/plain"
        )
    rows = month_entries(filters.month)
    matrix = report["matrix"]
    allowed = [
        p
        for p in report["people"]
        if (
            not request.GET.get("rol")
            or p["role"].lower() == request.GET["rol"].lower()
        )
        and (not request.GET.get("banda") or p["band"] == request.GET["banda"])
        and (
            not request.GET.get("persona")
            or p["name"] == request.GET["persona"]
        )
    ]
    if (
        request.GET.get("rol")
        or request.GET.get("banda")
        or request.GET.get("persona")
    ):
        from django.db.models import Q

        eligible = Q(pk__in=[])
        for person in allowed:
            eligible |= (
                Q(user_id__in=person.get("clockify_ids", []))
                if person.get("clockify_ids")
                else Q(user_name=person["name"])
            )
        rows = rows.filter(eligible)
    from apps.gse.services.cells import norm

    if filters.search:
        from django.db.models import Q

        matching = [
            r
            for r in matrix
            if norm(filters.search)
            in norm(
                " ".join(
                    str(r.get(k) or "")
                    for k in (
                        "name",
                        "clockify_id",
                        "role",
                        "band",
                        "project_name",
                        "business_id",
                        "manager",
                        "project_title",
                    )
                )
            )
        ]
        selected = Q(pk__in=[])
        for item in matching:
            person = (
                Q(user_id=item["clockify_id"])
                if item["clockify_id"]
                else Q(user_name=item["name"])
            )
            selected |= person & Q(project_id=item["project_id"])
        rows = rows.filter(selected)
    if request.GET.get("persona"):
        person = next(
            (p for p in report["people"] if p["id"] == request.GET["persona"]),
            None,
        )
        if person:
            ids = person.get("clockify_ids", [])
            rows = (
                rows.filter(user_id__in=ids)
                if ids
                else rows.filter(user_name=person["name"])
            )
        else:
            rows = rows.none()
    if request.GET.get("proyecto"):
        rows = rows.filter(project_id=request.GET["proyecto"])
    if "filas" in request.GET:
        # El enlace de categorías y los menús sólo acotan los registros ya
        # autorizados; no aceptan importes ni sustituyen las fuentes.
        import json

        from django.db.models import Q

        try:
            scope = json.loads(request.GET["filas"])
            if not isinstance(scope, list) or any(
                not isinstance(item, list)
                or len(item) != 3
                or any(not isinstance(value, str) for value in item)
                for item in scope
            ):
                raise ValueError
        except (ValueError, TypeError):
            return HttpResponse("Filtro de filas inválido.", status=400)
        selected = Q(pk__in=[])
        for user_id, name, project in scope:
            person = Q(user_id=user_id) if user_id else Q(user_name=name)
            selected |= person & Q(project_name=project)
        rows = rows.filter(selected)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID registro",
            "ID proyecto Clockify",
            "Proyecto",
            "ID persona",
            "Persona",
            "Rol",
            "Banda",
            "Delivery Manager",
            "ID proyecto",
            "Fecha",
            "Inicio",
            "Fin",
            "Horas",
            "Facturable",
            "Tarea",
            "Etiquetas",
            "Descripción",
        ]
    )
    by_id = {p["clockify_id"]: p for p in report["people"] if p["clockify_id"]}
    by_name = {
        norm(p["name"]): p for p in report["people"] if not p["clockify_id"]
    }
    projects = {r["project_id"]: r for r in matrix}
    for entry in rows.order_by("entry_date", "entry_id").iterator():
        person = (
            by_id.get(entry.user_id) or by_name.get(norm(entry.user_name)) or {}
        )
        project = projects.get(entry.project_id) or {}
        values = [
            entry.entry_id,
            entry.project_id,
            entry.project_name,
            entry.user_id,
            person.get("name", entry.user_name),
            person.get("role", ""),
            person.get("band", ""),
            project.get("manager", "Sin DM confirmado"),
            project.get("business_id", ""),
            entry.entry_date,
            entry.start,
            entry.end,
            round(entry.duration_seconds / 3600, 6),
            "Sí" if entry.billable else "No",
            entry.task_name,
            ", ".join(str(tag) for tag in entry.tags),
            entry.description,
        ]
        writer.writerow(
            [
                "'" + value
                if isinstance(value, str)
                and value.startswith(("=", "+", "-", "@"))
                else value
                for value in values
            ]
        )
    response = HttpResponse(
        "\ufeff" + output.getvalue(), content_type="text/csv; charset=utf-8"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="capacidad-clockify-{filters.month}.csv"'
    )
    return response


def kpi_context(request: HttpRequest) -> dict[str, Any]:
    """Independent cut summary, annual history and chart controls."""
    from rest_framework.exceptions import ValidationError

    from apps.portal.services import kpi_dm_store
    from apps.portal.services.kpi_screen import (
        KpiQuery,
        KpiQueryError,
        KpiSources,
        build_kpi_context,
    )

    query = KpiQuery(
        month=request.GET.get("mes", ""),
        cut=request.GET.get("corte", ""),
        history_year=request.GET.get("history_year", ""),
        year=request.GET.get("anio", ""),
        chart_year=request.GET.get("chart_year", ""),
        managers=tuple(request.GET.getlist("dm")),
        params={key: request.GET.getlist(key) for key in request.GET},
    )
    sources = KpiSources(
        load_history=load_kpi_history,
        latest_cut=kpi_dm_store.latest_kpi_cut,
        load_cut=kpi_dm_store.load_kpi_cut,
        monthly_cut=kpi_dm_store.monthly_kpi_cut,
    )
    try:
        context = build_kpi_context(query, timezone.localdate(), sources)
    except KpiQueryError as exc:
        raise ValidationError(str(exc)) from exc
    return dict(context)


def _period(request: HttpRequest) -> Period:
    """Periodo elegido (?periodo=anio|trimestre|mes), sin pasar de hoy."""
    return parse_period(
        {key: request.GET.get(key, "") for key in request.GET},
        timezone.localdate(),
    )


def _period_context(
    request: HttpRequest, period: Period, *, omit: tuple[str, ...] = ()
) -> dict[str, object]:
    """Selector de periodo y datos para conservarlo al cambiar de pestana."""
    picker = build_picker(
        period,
        timezone.localdate(),
        {
            key: request.GET.getlist(key)
            for key in request.GET
            if key not in omit
        },
    )

    return {"period": period, "picker": picker}


def _facturability_month(request: HttpRequest) -> str:
    """Ultimo mes del periodo elegido (o el actual)."""
    return _period(request).end_month


def _facturability_context(month: str, tab: str) -> dict[str, object]:
    """Datos comunes de las pestanas de Facturabilidad."""
    return {
        "active": "operativa",
        "loaded_at": timezone.localtime(),
        "month": month,
        "tab": tab,
    }


def facturabilidad_data(request: HttpRequest, period: Period) -> dict[str, Any]:
    """Facturabilidad de enero al mes elegido, por mes y del periodo."""
    from apps.portal.services import roc_billability

    if roc_billability.selected(request):
        return roc_billability.context(request, period, specialty=False)

    keys = year_months(period.end_month)
    published = (
        published_months(GENERAL, keys)
        if request.GET.get("roles") != "1"
        else {}
    )
    sources = (
        [load_month_sources(key) for key in keys if key not in published]
        if published
        else load_year_sources(period.end_month)
    )
    scope, role_options = _role_scope(request, sources, include_roc=True)
    live = {
        item.month: build_month_facturability(
            item.month,
            item.gse,
            item.error,
            scope
            if item.gse.get("capacidadHistorica")
            else _role_scope(request, [item], include_roc=True)[0],
        )
        for item in sources
    }
    months = (
        [
            general_metric(key, published[key])
            if key in published
            else live[key]
            for key in keys
        ]
        if published
        else list(live.values())
    )
    selected = combine_months(
        [item for item in months if item.month in period.months],
        period.label,
        period.label,
    )
    return {
        "months": months,
        "audit_months": keys,
        "published_months": list(published),
        "aer_comparison": aer_registered_comparison()
        if period.year == 2026
        else None,
        "selected": selected,
        "first": months[0],
        "in_period": period.months,
        "capacity_exclusions": [
            (item.month, item.gse.get("capacidadExcluidos", []))
            for item in sources
            if item.month in period.months and not item.error
        ],
        "errors": [item for item in months if item.error],
        "no_roster": ", ".join(
            item.short_label for item in months if item.notice
        ),
        "role_options": role_options,
    }


def especialidad_data(request: HttpRequest, period: Period) -> dict[str, Any]:
    """Cierres por especialidad, comparación mensual y acumulados."""
    from apps.portal.services import roc_billability

    if roc_billability.selected(request):
        return roc_billability.context(request, period, specialty=True)

    today = timezone.localdate()
    params = request.GET
    range_params = {
        "desde": params.get("especialidad_desde", params.get("desde", "")),
        "hasta": params.get("especialidad_hasta", params.get("hasta", "")),
    }
    comparison = parse_specialty_range(range_params, today)
    if len(comparison) > 24:
        comparison = []
    base_params = params.copy()
    for name in ("desde", "hasta", "especialidad_desde", "especialidad_hasta"):
        base_params.pop(name, None)
    keys = comparison or list(period.months)
    chart_keys = keys
    if not comparison and len(keys) == 1 and params.get("roles") != "1":
        chart_keys = year_months(keys[0])
    saved = published_months(SPECIALTY, chart_keys)
    published = {key: saved[key] for key in keys if key in saved}
    loaded = {
        key: load_month_sources(key) for key in keys if key not in published
    }
    historical_roles = [
        MonthSources(key, {"areas": [{"area": row["name"]} for row in rows]})
        for key, rows in published.items()
    ]
    scope, role_options = _role_scope(
        request,
        [*loaded.values(), *historical_roles],
        include_lab=True,
        include_roc=True,
    )
    show_roc = "roc" in scope[0]
    roc_sources = {
        key: load_month_sources(key)
        for key, rows in published.items()
        if show_roc and not any(role_key(row["name"]) == "roc" for row in rows)
    }
    monthly = {}
    for key in keys:
        if key in published:
            rows = specialty_rows(key, published[key], scope[0])
            if key in roc_sources and not roc_sources[key].error:
                rows += tuple(
                    row
                    for row in build_specialties(
                        roc_sources[key].gse,
                        key,
                        (frozenset({"roc"}), scope[1]),
                    )
                    if role_key(row.name) == "roc"
                )
            monthly[key] = rows
            continue
        item = loaded[key]
        roles = scope[0] - LAB_KEYS if key >= LAB_START else scope[0]
        rows = tuple(
            replace(row, name=LAB_LABEL)
            if role_key(row.name) in LAB_KEYS
            else row
            for row in build_specialties(item.gse, key, (roles, scope[1]))
            if params.get("roles") != "1" or role_key(row.name) in roles
        )
        if key >= LAB_START and scope[0] & LAB_KEYS and not item.error:
            rows += (specialty_zero_lab(),)
        monthly[key] = rows

    valid = {key for key in keys if key in published or not loaded[key].error}
    period_keys = [
        key
        for key in keys
        if key in valid
        and (
            comparison
            or period.kind not in (KIND_YEAR, KIND_QUARTER)
            or not published
            or key in published
        )
    ]
    period_rows = [monthly[key] for key in period_keys]
    label = (
        f"{comparison[0]} a {comparison[-1]}" if comparison else period.label
    )
    specialties = merge_specialties(period_rows)
    if (
        not comparison
        and period.kind == KIND_QUARTER
        and len(period_keys) == MONTHS_PER_QUARTER
    ):
        divisor = QUARTER_HOURS.get(period_keys[0]) or sum(
            person_month_hours(key) for key in period_keys
        )
        specialties = aggregate_specialties(period_rows, divisor)
    live_metrics = [
        build_month_facturability(
            key,
            loaded[key].gse,
            loaded[key].error,
            (scope[0] - LAB_KEYS if key >= LAB_START else scope[0], scope[1]),
        )
        for key in period_keys
        if key not in published
    ]
    selected = combine_months(live_metrics, label, label)
    if params.get("roles") == "1" or any(
        key in published for key in period_keys
    ):
        selected = specialty_selected(period_keys, monthly, label)
    if comparison and len(period_keys) > 1:
        divisor = sum(person_month_hours(key) for key in period_keys)
        if divisor:
            specialties = aggregate_specialties(period_rows, divisor)
            total = specialty_total(specialties, divisor)
            selected = replace(
                selected, variable_hc=total.variable_hc, free_fte=total.free_fte
            )

    group_keys = []
    if comparison:
        group_keys = [
            (f"{build_month_facturability(key, {}).label} {key[:4]}", [key])
            for key in comparison
        ]
    elif period.kind == KIND_YEAR or period.kind == KIND_QUARTER:
        group_keys = [
            (f"Q{(int(keys_in_group[0][5:]) - 1) // 3 + 1}", keys_in_group)
            for index in range(0, len(period.months), MONTHS_PER_QUARTER)
            if (
                keys_in_group := period.months[
                    index : index + MONTHS_PER_QUARTER
                ]
            )
        ]

    groups = []
    grouped_rows = []
    for label, group in group_keys:
        available = [
            key
            for key in group
            if key in (valid if comparison else period_keys)
        ]
        divisor = sum(person_month_hours(key) for key in available)
        if not comparison and len(available) == MONTHS_PER_QUARTER:
            divisor = QUARTER_HOURS.get(available[0], divisor)
        rows = [monthly[key] for key in available]
        metrics = (
            aggregate_specialties(rows, divisor)
            if rows and not comparison
            else next(iter(rows), ())
        )
        total = specialty_total(metrics, divisor) if metrics else None
        groups.append(
            {
                "label": label,
                "partial": not comparison
                and 0 < len(available) < MONTHS_PER_QUARTER,
                "headcount": total.headcount if total else 0,
                "total": total,
            }
        )
        grouped_rows.append({row.name: row for row in metrics})

    names = dict.fromkeys(name for group in grouped_rows for name in group)
    chart_months = []
    for key in chart_keys:
        rows = monthly.get(key) if key in valid else ()
        if key not in monthly and key in saved:
            rows = specialty_rows(key, saved[key], scope[0])
        if rows:
            month = build_month_facturability(key, {})
            total = specialty_total(rows, month.person_hours)
            roles = {
                row.name: row.free_fte
                if key in saved
                else specialty_total((row,), month.person_hours).free_fte
                for row in rows
            }
            chart_months.append(
                {
                    "month": key,
                    "label": month.short_label,
                    "fixed": total.fixed_hc,
                    "variable": total.variable_hc,
                    "free": sum(roles.values()),
                    "roles": roles,
                }
            )
    return {
        "selected": selected,
        "specialties": specialties,
        "specialty_quarters": groups,
        "quarterly_specialties": [
            {
                "name": name,
                "quarters": [group.get(name) for group in grouped_rows],
            }
            for name in names
        ],
        "specialty_chart_months": chart_months,
        "audit_months": keys,
        "headcount": sum(row.headcount for row in specialties),
        "dev_free": next(
            (
                row.free_fte
                for row in specialties
                if role_key(row.name) == "dev"
            ),
            None,
        ),
        "error": " · ".join(
            item.error
            for item in (*loaded.values(), *roc_sources.values())
            if item.error
        ),
        "role_options": role_options,
        "comparison_from": comparison[0]
        if comparison
        else period.months[max(0, len(period.months) - 3)],
        "comparison_to": comparison[-1] if comparison else period.end_month,
        "comparison_active": bool(comparison),
        "picker_active_kind": "rango" if comparison else period.kind,
        "comparison_invalid": not comparison and any(range_params.values()),
        "comparison_latest": timezone.localdate().isoformat()[:7],
        "comparison_reset": "?" + base_params.urlencode(),
    }


def recurso_data(request: HttpRequest, period: Period) -> dict[str, Any]:
    """Facturabilidad de cada persona, de enero al mes elegido."""
    keys = list(period.months)
    if request.GET.get("ventana") == "3":
        index = int(period.end_month[:4]) * 12 + int(period.end_month[5:7]) - 1
        keys = [
            f"{n // 12:04d}-{n % 12 + 1:02d}"
            for n in range(index - 2, index + 1)
        ]
    sources = [load_month_sources(key) for key in keys]
    scope, role_options = _role_scope(request, sources)
    rows = build_resources([(item.month, item.gse) for item in sources], scope)
    personnel = request.GET.get("personal", "todos")
    if personnel not in {"todos", "activo", "baja", "sin_confirmar"}:
        personnel = "todos"
    population = {
        "total": len(rows),
        "activos": sum(row.roster_status == "activo" for row in rows),
        "bajas": sum(row.roster_status == "baja" for row in rows),
        "sin_confirmar": sum(
            row.roster_status == "sin_confirmar" for row in rows
        ),
    }
    if personnel != "todos":
        rows = tuple(row for row in rows if row.roster_status == personnel)
    by_month, overall = team_averages(rows, len(sources))
    labels = [
        build_month_facturability(item.month, {}).short_label
        for item in sources
    ]
    month_params = request.GET.copy()
    month_params["periodo"] = "mes"
    month_params["mes"] = period.end_month
    month_params.pop("ventana", None)
    window_params = month_params.copy()
    window_params["ventana"] = "3"
    hours_params = request.GET.copy()
    hours_params["vista"] = "horas"
    percent_params = request.GET.copy()
    percent_params.pop("vista", None)
    hours_view = request.GET.get("vista") == "horas"
    hours_rows = []
    if hours_view:
        from apps.portal.services.resource_billable_hours import monthly_rows

        hours_rows = monthly_rows(rows, keys)
        for row, percent_row in zip(hours_rows, rows, strict=True):
            for item, percent in zip(
                row["months"], percent_row.percents, strict=True
            ):
                item["percent"] = percent
            row["average"] = percent_row.average
            values = [m["hours"] for m in row["months"]]
            row["total"] = (
                round(sum(v for v in values if v is not None), 2)
                if any(v is not None for v in values)
                else None
            )
            row["partial"] = any(v is None for v in values)
    return {
        "hours_view": hours_view,
        "hours_rows": hours_rows,
        "resource_months": keys,
        "hours_query": "?" + hours_params.urlencode(),
        "percent_query": "?" + percent_params.urlencode(),
        "resource_month_query": "?" + month_params.urlencode(),
        "resource_window_query": "?" + window_params.urlencode(),
        "labels": labels,
        "workdays": [count_business_days(item.month) for item in sources],
        "rows": rows,
        "team_by_month": by_month,
        "team_average": overall,
        "personnel": personnel,
        "population": population,
        "no_roster": ", ".join(
            label
            for label, item in zip(labels, sources, strict=True)
            if item.gse.get("plantillaAviso")
        ),
        "error": " · ".join(
            f"{item.month}: {item.error}" for item in sources if item.error
        ),
        "role_options": role_options,
    }


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def facturabilidad(request: HttpRequest) -> HttpResponse:
    """
    Muestra la facturabilidad de enero al mes elegido.

    Args:
        request: Peticion HTTP; acepta ?periodo=anio|trimestre|mes y el
            filtro de roles.

    Returns:
        La pagina de Facturabilidad.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    period = _period(request)
    context = _facturability_context(period.end_month, "general")
    context.update(_period_context(request, period))
    context.update(facturabilidad_data(request, period))

    return render_page(request, "pages/billability.html", context)


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def facturabilidad_especialidad(request: HttpRequest) -> HttpResponse:
    """
    Muestra la facturabilidad del mes por especialidad.

    Args:
        request: Peticion HTTP; acepta ?periodo=anio|trimestre|mes y el
            filtro de roles.

    Returns:
        La pagina por especialidad.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    period = _period(request)
    context = _facturability_context(period.end_month, "especialidad")
    context.update(
        _period_context(
            request,
            period,
            omit=("desde", "hasta", "especialidad_desde", "especialidad_hasta"),
        )
    )
    context.update(especialidad_data(request, period))

    return render_page(request, "pages/billability_specialty.html", context)


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def facturabilidad_recurso(request: HttpRequest) -> HttpResponse:
    """
    Muestra la facturabilidad de cada persona, de enero al mes elegido.

    Args:
        request: Peticion HTTP; acepta ?periodo=anio|trimestre|mes y el
            filtro de roles.

    Returns:
        La pagina por recurso.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    period = _period(request)
    context = _facturability_context(period.end_month, "recurso")
    context.update(_period_context(request, period))
    context.update(recurso_data(request, period))

    return render_page(request, "pages/billability_resource.html", context)


def _peek_investment() -> InvestmentView | None:
    """Inversion del mes actual solo si ya se leyo (para Operativa)."""
    month = str(timezone.localdate().strftime("%Y-%m"))
    sources = peek_month_sources(month)

    if sources is None:
        return None

    return build_investment_view(sources.gse, month)


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def inversion(request: HttpRequest) -> HttpResponse:
    """
    Muestra la inversión acumulada de los proyectos activos EVA 1 y EVA 3.

    Args:
        request: Petición HTTP; un mes en la URL no limita el acumulado.

    Returns:
        La pagina de inversion.
    """
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())

    month = _facturability_month(request)
    context = _facturability_context(month, "inversion")
    context.update(inversion_data(month))

    return render_page(request, "pages/investment.html", context)


LAB_LABEL = "Lab IA"


def _role_scope(
    request: HttpRequest,
    sources: list[MonthSources],
    *,
    include_lab: bool = False,
    include_roc: bool = False,
) -> tuple[tuple[frozenset[str], None], list[RoleOption]]:
    """
    Roles elegidos (?roles=1&rol=DEV&rol=QA) o, si no hay, los operativos.

    Args:
        request: Peticion HTTP.
        sources: Meses leidos, para saber que roles existen.
        include_lab: Incluye R&D en la vista por especialidad.
        include_roc: Ofrece ROC como selección opcional.

    Returns:
        ((claves de roles, hoy), opciones para el filtro).
    """
    all_roles = list_roles(item.gse for item in sources)
    allowed = default_role_keys(all_roles)
    allowed |= {
        role_key(area["area"])
        for item in sources
        if item.gse.get("capacidadHistorica")
        for area in item.gse.get("areas", [])
    }
    if include_lab:
        allowed |= {role_key(name) for name in all_roles} & LAB_KEYS
    if include_roc:
        allowed |= {"roc"}
        if not any(role_key(name) == "roc" for name in all_roles):
            all_roles = (*all_roles, "ROC")
    available = tuple(name for name in all_roles if role_key(name) in allowed)

    if request.GET.get("roles") == "1":
        chosen = frozenset(
            role_key(name)
            for name in request.GET.getlist("rol")
            if role_key(name) in allowed
        )
    else:
        chosen = default_role_keys(available)
        if include_lab:
            chosen |= allowed & LAB_KEYS

    if include_roc and "roc" in chosen:
        chosen = frozenset({"roc"})

    options = [
        RoleOption(
            label=name,
            key=role_key(name),
            checked=role_key(name) in chosen,
            display=LAB_LABEL
            if include_lab and role_key(name) in LAB_KEYS
            else display_role(name),
        )
        for name in available
    ]

    return (chosen, None), options


def operations_summary_data(refresh: bool = False, *, team: str = "") -> Any:
    """Serie mensual del mismo origen que Capacidad instalada y el Resumen."""
    from apps.portal.services import operational_results
    from apps.portal.services.capacity_range import (
        installed_month_facturability,
    )

    today = timezone.localdate()
    month = today.strftime("%Y-%m")
    key = _operations_summary_key(team)
    durable = operational_results.enabled()
    cached = None if durable else cache.get(key)
    if cached is not None and cache.get(key + ":fresh") and not refresh:
        return cached
    keys = year_months(month)
    if team == "ROC":
        from apps.portal.services.roc_billability import month_metric

        months = [month_metric(key) for key in keys]
    else:
        closed = published_months(GENERAL, [key for key in keys if key < month])
        months = [
            general_metric(key, closed[key])
            if key in closed
            else installed_month_facturability(key)
            for key in keys
        ]
    summary = build_operations_summary(months, month_closed=False)
    if not durable and months and not summary.errors:
        cache.set(key, summary, 86400)
        cache.set(key + ":fresh", True, _OPS_FRESH_SECONDS)
    return summary


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def eva3_cerrados(request: HttpRequest) -> HttpResponse:
    """Historico AER/T&M finalizado en 2026, exclusivamente desde MPB."""
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())
    return render_page(request, "partials/eva3_closed.html", eva3_closed_data())


def eva3_closed_data() -> dict[str, Any]:
    """Conserva el histórico AER/T&M de MPB y su corte de 2026."""
    from apps.ejecutivo.services.aer_tym_summary import (
        build_summary_row,
        find_mpb_header,
        resolve_columns,
    )
    from apps.portal.services.eva1 import build_eva1_view
    from core.exceptions import DashboardError
    from core.sheets.factory import build_sheet_repository

    error = ""
    rows = []
    try:
        values = build_sheet_repository().read_values("MPB")
        header = find_mpb_header(values)
        if header is None:
            error = "No se pudieron identificar los encabezados de MPB."
        else:
            columns = resolve_columns(values[header])
            for row in values[header + 1 :]:
                item = build_summary_row(
                    row, columns, timezone.localdate(), closed_year=2026
                )
                if item is not None:
                    rows.append(item)
    except DashboardError as exc:
        error = exc.build_message()
    return {
        "projects": build_eva1_view(rows).projects,
        "historic_rows": rows,
        "error": error,
    }


@require_capability("view_operations", whole_portfolio=True)
def eva3_cerrados_burn(request: HttpRequest) -> HttpResponse:
    """Rellena el Burn de un proyecto AER cerrado."""
    import json

    if _needs_login(request):
        return JsonResponse({"error": "Inicia sesion"}, status=401)
    if request.method != "POST":
        return JsonResponse({"error": "Usa POST"}, status=405)
    try:
        project_id = json.loads(request.body).get("id", "")
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("Falta ID")
        return JsonResponse(fill_closed_burn(project_id))
    except Exception as error:  # noqa: BLE001
        return JsonResponse({"error": str(error)}, status=502)


@require_GET
@period_view
@require_capability("view_costs", whole_portfolio=True)
def ingresos(request: HttpRequest) -> HttpResponse:
    """Devuelve ingresos y cobranza de DataRevenue del ejercicio 2026."""
    from django.http import JsonResponse

    from apps.portal.services.revenue import load_revenue
    from core.exceptions import DashboardError

    if _needs_login(request):
        return JsonResponse({"error": "Inicia sesion"}, status=401)
    try:
        return JsonResponse(load_revenue())
    except (DashboardError, ValueError):
        return JsonResponse(
            {"error": "No se pudo consultar DataRevenue"},
            status=502,
        )


@require_GET
@period_view
def costos_revenue(request: HttpRequest) -> HttpResponse:
    """Devuelve costos preparados o calcula el desglose de un proyecto."""
    from django.http import JsonResponse

    from apps.portal.services.finance_review import presentation
    from apps.portal.services.financial_sources import financial_reader
    from apps.portal.services.revenue_costs import (
        calculate_project_cost,
        cost_summary,
        key,
    )
    from core.exceptions import DashboardError

    if _needs_login(request):
        return JsonResponse({"error": "Inicia sesion"}, status=401)
    from apps.access.checks import resolve

    access = resolve(request)
    account_name = request.GET.get("nombre", "").strip()
    if access.enforced and not access.can("view_costs"):
        return JsonResponse({"error": "Sin acceso a costos"}, status=403)
    if account_name and not access.scope.allows_account(account_name):
        return JsonResponse({"error": "No existe esa cuenta"}, status=404)
    if not account_name and not access.scope.unrestricted:
        # El resumen es del equipo completo: no se recorta por cuenta.
        return JsonResponse({"error": "Sin acceso a costos"}, status=403)

    def prepare_missing(summary: Any) -> Any:
        from apps.portal.services import financial_results

        if (
            financial_results.enabled()
            and financial_results.read_snapshot().get("loaded_at")
        ):
            return {**summary, "preparing": False}
        if any(
            p.get("cost") is None and not p.get("future")
            for p in summary.get("projects", [])
        ):
            from apps.portal.services.executive_refresh import (
                refresh_status,
                request_refresh,
            )

            status = (
                request_refresh()
                if request.GET.get("actualizar") != "1"
                else refresh_status()
            )
            summary = {
                **summary,
                "preparing": status.get("state")
                in {"queued", "running", "busy"},
            }
        return summary

    try:
        pid = request.GET.get("id")
        account = request.GET.get("nombre", "").strip()
        from apps.portal.services.cost_audit_cache import (
            prepared_detail,
            prepared_summary,
            remember,
            remember_summary,
            summary_key,
        )

        opportunity = request.GET.get("oportunidad", "").strip()
        if pid and opportunity:
            from apps.portal.services.opportunity_cost_scope import (
                load_opportunity_detail,
            )

            if not account:
                return JsonResponse(
                    {"error": "Falta la cuenta de la oportunidad"}, status=400
                )
            detail = load_opportunity_detail(
                financial_reader(), pid, account, opportunity
            )
            if detail is None:
                return JsonResponse(
                    {
                        "error": "El ID no pertenece a la oportunidad "
                        "y periodo seleccionados"
                    },
                    status=400,
                )
            return JsonResponse(presentation(request, detail))
        if not pid and request.GET.get("actualizar") != "1":
            prepared = prepared_summary(account or None)
            if prepared is not None:
                return JsonResponse(
                    presentation(request, prepare_missing(prepared))
                )
        if pid:
            prepared = prepared_detail(pid, account or None)
            if prepared is not None:
                return JsonResponse(presentation(request, prepared))
        if pid and account:
            from apps.portal.services.revenue_costs import project_ids

            if pid.casefold() not in {
                p.casefold()
                for p in project_ids(financial_reader(), account)
            }:
                return JsonResponse(
                    {"error": "El proyecto no pertenece a esta cuenta"},
                    status=400,
                )
        result = (
            calculate_project_cost(pid)
            if pid
            else cost_summary(account=account or None)
        )
        from apps.portal.services.project_profitability import (
            add_project_revenue,
        )

        if pid and account and pid.upper().startswith("ROC."):
            from apps.portal.services.revenue_costs import account_project_cost

            scoped = account_project_cost(pid, account)
            if scoped:
                result = {
                    k: v
                    for k, v in scoped.items()
                    if k not in {"entries", "entry_months", "entry_details"}
                }
        result = add_project_revenue(
            result, financial_reader(), account or None
        )
        if pid:
            remember(result, account or None)
            from apps.portal.services import financial_results

            if not financial_results.enabled():
                cache.delete(summary_key(account or None))
        else:
            result = prepare_missing(remember_summary(result, account or None))
        return JsonResponse(presentation(request, result))
    except (DashboardError, ValueError) as error:
        message = (
            error.detail if isinstance(error, DashboardError) else str(error)
        )
        if request.GET.get("id"):
            from apps.portal.services import financial_results

            if not financial_results.enabled():
                cache.set(key(request.GET["id"]) + ":error", message, 300)
        return JsonResponse({"error": message}, status=502)


@require_GET
@period_view
@require_capability("view_costs")
def costos_detalle(request: HttpRequest) -> HttpResponse:
    """Muestra costos, estados y personas con sus bandas y tarifas."""
    scope = scope_for(request)
    named = request.GET.get("nombre", "").strip()
    if named and not scope.allows_account(named):
        raise Http404("No existe esa cuenta.")
    if not named and not scope.unrestricted:
        # El listado completo es del portafolio entero.
        raise PermissionDenied
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())
    from apps.portal.services.return_navigation import (
        account_back_url,
        financial_view_links,
    )

    account = request.GET.get("nombre", "").strip()
    back = account_back_url(account)
    navigation = return_context(request, back, account or "Resumen ejecutivo")
    return render_page(
        request,
        "pages/costs.html",
        {
            "active": "ejecutiva",
            "loaded_at": timezone.localtime(),
            "cost_account": account,
            **financial_view_links(account, navigation["back_url"]),
            "cost_back": navigation["back_url"],
            "cost_back_label": navigation["back_label"],
            "executive_label": period.label
            if (period := executive_period())
            else "2026",
        },
    )


def render_page(
    request: HttpRequest, template: str, context: dict[str, Any]
) -> HttpResponse:
    """Pinta con la plantilla anterior, o con la que la pagina nueva pida.

    pages.* fija request.portal_template para servir la plantilla de
    frontend/ con la misma vista (y los mismos calculos).
    """
    return render(
        request, getattr(request, "portal_template", template), context
    )


@require_GET
@period_view
@require_capability("view_executive", whole_portfolio=True)
def todas_cuentas(request: HttpRequest) -> HttpResponse:
    """Full 2026 financial account audit, including intermediate and pending."""
    if _needs_login(request):
        return redirect_to_login(request.get_full_path())
    from apps.portal.services.account_profitability import (
        load_account_profitability,
    )

    try:
        data = load_account_profitability()
        context = {
            "active": "ejecutiva",
            "accounts": data["accounts"],
            "year": data["year"],
        }
    except Exception:  # noqa: BLE001
        context = {
            "active": "ejecutiva",
            "accounts": [],
            "year": 2026,
            "error": "No se pudo consultar Google Sheets. Intenta nuevamente.",
        }
    from django.urls import reverse

    query = executive_query_string()
    context["executive_query"] = query
    from apps.portal.services.financial_groups import available, grouped_rows
    from apps.portal.services.return_navigation import return_context

    context.update(
        return_context(
            request,
            reverse("portal:ejecutiva") + (f"?{query}" if query else ""),
            "Resumen ejecutivo",
        )
    )

    context["financial_groups"] = available(resolve(request).scope)
    context["accounts"] = grouped_rows(
        context["accounts"], context["financial_groups"]
    )
    period = executive_period()
    context["executive_label"] = period.label if period else ""
    context["loaded_at"] = timezone.localtime()
    return render_page(request, "pages/all_accounts.html", context)


@require_http_methods(["GET", "POST"])
def acuerdos_ejecutivos(request: HttpRequest) -> HttpResponse:
    """Lista y guarda acuerdos segun la capacidad y el alcance de la persona."""
    from django.http import JsonResponse

    from apps.portal.services import agreements

    if _needs_login(request):
        return JsonResponse({"error": "Inicia sesion"}, status=401)
    access = resolve(request)
    writing = request.method == "POST"
    if not agreements.may(access, write=writing):
        return JsonResponse(
            {"error": "No tienes acceso a esta información."}, status=403
        )
    scope = access.scope
    locked = request.GET.get("account", "").strip()
    if writing:
        instance = None
        if request.POST.get("id"):
            instance = agreements.find_agreement(scope, request.POST["id"])
            if instance is None:
                return JsonResponse(
                    {"error": "El registro no existe"}, status=404
                )
        if (
            locked
            and instance
            and (
                agreements.agreement_account_key(instance.account)
                != agreements.agreement_account_key(locked)
            )
        ):
            return JsonResponse(
                {"error": "El registro no pertenece a esta cuenta"}, status=404
            )
        status_change = request.POST.get("action") == "status"
        try:
            if status_change:
                if instance is None:
                    return JsonResponse(
                        {"error": "Indica el registro a actualizar"},
                        status=400,
                    )
                agreements.change_status(
                    instance, request.POST.get("status", "")
                )
            else:
                values = request.POST.copy()
                if locked:
                    values["account"] = locked
                agreements.save_agreement(scope, values, instance)
        except agreements.InvalidStatusError:
            return JsonResponse({"error": "Estado no valido"}, status=400)
        except agreements.InvalidAgreementError as error:
            return JsonResponse({"errors": error.errors}, status=400)
        except agreements.OutOfScopeError:
            return JsonResponse(
                {"error": "No tienes acceso a esa cuenta."}, status=403
            )
    rows = agreements.visible_agreements(
        scope, locked, request.GET.get("pending_only") == "1"
    )
    return JsonResponse(
        {"items": rows, "can_edit": agreements.may(access, write=True)}
    )


def authorized_account(request: HttpRequest, slug: str) -> str | HttpResponse:
    """Nombre de la cuenta pedida, o la respuesta si no puede abrirse.

    Una cuenta fuera del alcance no existe (404); sin permiso para leer
    cuentas, 403. Si el portafolio no carga, vuelve a Operativa.
    """
    client = request.GET.get("nombre", "").strip()
    if not client:
        portfolio = load_portfolio()
        found = find_account(portfolio.projects, slug)
        if found is None:
            if portfolio.error:
                return redirect("portal:operativa")
            raise Http404("No existe esa cuenta.")
        client = found[0]
    access = resolve(request)
    if not access.scope.allows_account(client):
        raise Http404("No existe esa cuenta.")
    if access.enforced and not (
        access.can("view_operations") or access.can("view_agreements")
    ):
        raise PermissionDenied
    return client


@require_GET
@period_view
def cuenta_financiera(request: HttpRequest) -> HttpResponse:
    """Devuelve la informacion financiera de una cuenta."""
    from django.http import JsonResponse

    from apps.portal.services.account_profitability import (
        load_account_profitability,
    )
    from core.utils.text import normalize_name

    if _needs_login(request):
        return JsonResponse({"error": "Inicia sesion"}, status=401)
    name = request.GET.get("nombre", "")
    access = resolve(request)
    if access.enforced and not access.can("view_costs"):
        return JsonResponse({"error": "Sin acceso a costos"}, status=403)
    if not access.scope.allows_account(name):
        return JsonResponse({"error": "No existe esa cuenta"}, status=404)
    try:
        accounts = load_account_profitability()["accounts"]
        account = next(
            (
                a
                for a in accounts
                if normalize_name(a["name"]) == normalize_name(name)
            ),
            None,
        )
        return JsonResponse({"account": account, "year": 2026})
    except Exception:  # noqa: BLE001
        return JsonResponse(
            {"error": "No se pudo consultar la informacion financiera"},
            status=502,
        )

"""Rutas de las vistas nuevas del portal."""

from django.urls import path

from apps.portal import pages, roc_capacity, views
from apps.portal.profitability_pages import legacy_profitability, profitability

"""BKD.120.011 - Rutas del portal
Ejecutiva en la raiz, Operativa y Comercial. Capacidad instalada,
proyectos y Facturabilidad por area tienen sus propias paginas del portal.
"""

app_name = "portal"

urlpatterns = [
    path("operativa/cuentas/", profitability, name="profitability"),
    path(
        "operativa/cuentas/estado/",
        profitability,
        {"level": "account"},
        name="profitability_account",
    ),
    path(
        "operativa/cuentas/proyecto/",
        profitability,
        {"level": "project"},
        name="profitability_project",
    ),
    path("rentabilidad/", legacy_profitability),
    path("rentabilidad/cuenta/", legacy_profitability, {"level": "account"}),
    path("rentabilidad/proyecto/", legacy_profitability, {"level": "project"}),
    path(
        "finanzas/grupo/<int:group_id>/",
        pages.financial_group,
        name="financial_group",
    ),
    path(
        "operativa/capacidad-roc/", roc_capacity.capacity, name="capacidad_roc"
    ),
    path("guia-de-interfaz/", pages.guia, name="guia_interfaz"),
    path(
        "ejecutiva/oportunidades/",
        pages.margins,
        name="oportunidades_financieras",
    ),
    path("diccionario-datos/", pages.dictionary, name="diccionario_datos"),
    path(
        "ejecutiva/actualizacion/",
        views.actualizacion_ejecutiva,
        name="actualizacion_ejecutiva",
    ),
    path(
        "ejecutiva/acuerdos/",
        views.acuerdos_ejecutivos,
        name="acuerdos_ejecutivos",
    ),
    path("ejecutiva/cuentas/", pages.all_accounts, name="todas_cuentas"),
    path(
        "ejecutiva/costos/detalle/",
        pages.costs,
        name="costos_detalle",
    ),
    path(
        "cuenta/financiera/", views.cuenta_financiera, name="cuenta_financiera"
    ),
    path("ejecutiva/costos/", views.costos_revenue, name="costos_revenue"),
    path("ejecutiva/ingresos/", views.ingresos, name="ingresos"),
    path(
        "operativa/eva3/cerrados/burn/",
        views.eva3_cerrados_burn,
        name="eva3_cerrados_burn",
    ),
    path("operativa/eva3/cerrados/", pages.eva3_cerrados, name="eva3_cerrados"),
    path("", pages.executive, name="ejecutiva"),
    path(
        "proyectos/<str:project_id>/",
        pages.project_detail,
        name="proyecto_detalle",
    ),
    path(
        "capacidad-instalada/",
        pages.capacity_daily,
        name="capacidad_detalle",
    ),
    path("operativa/", pages.operativa, name="operativa"),
    path("comercial/", pages.commercial, name="comercial"),
    path("operativa/eva-1/", pages.eva1, name="eva1"),
    path(
        "operativa/eva-1/summary/",
        pages.summary_inventory,
        name="summary_inventory",
    ),
    path("operativa/inversion/", pages.investment, name="inversion"),
    path(
        "operativa/facturabilidad/",
        pages.billability,
        name="facturabilidad",
    ),
    path(
        "operativa/facturabilidad/especialidad/",
        pages.billability_specialty,
        name="facturabilidad_especialidad",
    ),
    path(
        "operativa/facturabilidad/recurso/",
        pages.billability_resource,
        name="facturabilidad_recurso",
    ),
    path(
        "operativa/facturabilidad/area/",
        pages.billability_area,
        name="facturabilidad_area",
    ),
    path(
        "operativa/kpis-delivery-managers/",
        pages.kpis_dm,
        name="kpis_dm",
    ),
    path("operativa/eva-2/", pages.eva2, name="eva2"),
    path("operativa/eva-4/", pages.eva4, name="eva4"),
    path("operativa/eva-3/", pages.eva3, name="eva3"),
    path(
        "operativa/capacidad-instalada/",
        pages.capacity,
        name="capacidad",
    ),
    path(
        "operativa/capacidad-instalada/exportar/",
        views.capacidad_instalada_csv,
        name="capacidad_csv",
    ),
    path("cuenta/<slug:slug>/", pages.account, name="cuenta"),
    path("cuenta/<slug:slug>/horas/", pages.account_hours, name="cuenta_horas"),
    path("proyecto/<str:project_id>/", pages.project, name="proyecto"),
    path(
        "operativa/delivery-manager/<slug:slug>/",
        pages.delivery_manager,
        name="delivery_manager",
    ),
]

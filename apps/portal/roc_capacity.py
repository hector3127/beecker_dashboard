"""Consulta protegida de la base ROC, sin solicitudes a Clockify al navegar."""

import calendar
import csv
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.access.checks import require_capability
from apps.portal.models import RocClockifyImport
from apps.portal.services.roc_monthly_capacity import (
    capacity_entries,
    monthly_summary,
)


@require_GET
@require_capability("view_operations", whole_portfolio=True)
def capacity(request):
    """Consulta horas por persona y servicio sin inferir jornadas."""
    if settings.PORTAL_LOGIN_REQUIRED and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    run = RocClockifyImport.objects.order_by("-imported_at", "-pk").first()
    month = request.GET.get(
        "mes", run.end_date.strftime("%Y-%m") if run else "2026-11"
    )
    error = ""
    try:
        start = date.fromisoformat(month + "-01")
        if start.year != 2026:
            raise ValueError
    except ValueError:
        start = date(2026, 11, 1)
        month = "2026-11"
        error = "Selecciona un mes de 2026."
    end = start.replace(day=calendar.monthrange(start.year, start.month)[1])
    rows = capacity_entries(month).filter(entry_date__range=(start, end))
    from apps.portal.services.roc_consumption import (
        current_mapping,
        entry_category,
        filter_category,
        project_categories,
    )

    category = request.GET.get("categoria", "")
    rows = filter_category(rows, category)
    person = request.GET.get("persona", "").strip()[:100]
    service = request.GET.get("servicio", "").strip()[:100]
    people_options = list(
        rows.values("user_id", "user").distinct().order_by("user")
    )
    service_options = list(
        rows.values_list("service", flat=True).distinct().order_by("service")
    )
    if person:
        rows = rows.filter(user_id=person)
    if service:
        rows = rows.filter(
            service="" if service == "sin-clasificar" else service
        )

    def person_href(user_id):
        params = request.GET.copy()
        params["mes"] = month
        params["persona"] = user_id
        params["vista"] = "registros"
        for key in ("pagina", "matriz_pagina", "formato"):
            params.pop(key, None)
        return "?" + params.urlencode() + "#roc-person-detail"

    back_params = request.GET.copy()
    back_params["mes"] = month
    for key in ("persona", "pagina", "matriz_pagina", "formato"):
        back_params.pop(key, None)
    person_name = next(
        (row["user"] for row in people_options if row["user_id"] == person),
        "Persona sin registros",
    )
    search = request.GET.get("buscar", "").strip()[:200]
    billable = request.GET.get("facturable", "")
    if request.GET.get("ui") == "instalada":
        from apps.capacidad.services.capacity_text import (
            normalize_capacity_text,
        )
        from apps.portal.services.roc_installed import installed_roc

        source = installed_roc(month, category)
        matching = Q(pk__in=[])
        for item in source.get("filas", []):
            if request.GET.get("rol") and item["rol"] != request.GET["rol"]:
                continue
            if (
                request.GET.get("banda")
                and item["banda"] != request.GET["banda"]
            ):
                continue
            text = " ".join(
                str(item.get(key, ""))
                for key in (
                    "nombre",
                    "idProyecto",
                    "proyecto",
                    "dm",
                    "clockifyId",
                )
            )
            if search and normalize_capacity_text(
                search
            ) not in normalize_capacity_text(text):
                continue
            matching |= Q(
                user_id=item["clockifyId"], project=item["idProyecto"]
            )
        rows = rows.filter(matching)
    elif search:
        rows = rows.filter(
            Q(user__icontains=search)
            | Q(project__icontains=search)
            | Q(client__icontains=search)
            | Q(description__icontains=search)
            | Q(task__icontains=search)
        )
    if billable in {"si", "no"}:
        rows = rows.filter(billable=billable == "si")
    tab = request.GET.get("vista", "matriz")
    if tab not in {"matriz", "recursos", "registros"}:
        tab = "matriz"
    size = (
        int(request.GET.get("filas", "25"))
        if request.GET.get("filas", "25") in {"25", "50", "100"}
        else 25
    )
    order = request.GET.get("orden", "fecha")
    ordering = {
        "fecha": ("-entry_date", "user", "entry_id"),
        "persona": ("user", "-entry_date", "entry_id"),
        "proyecto": ("project", "user", "entry_id"),
        "horas": ("-duration_seconds", "entry_id"),
    }
    ordered = rows.order_by(*ordering.get(order, ordering["fecha"]))

    if request.GET.get("formato") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="roc-{month}.csv"'
        )
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(
            [
                "Project",
                "Client",
                "Description",
                "Task",
                "User",
                "Group",
                "Tags",
                "Type",
                "Billable",
                "Start Date",
                "Duration (decimal)",
                "Month",
                "Service",
                "Clockify ID",
                "Grupo ROC",
                "Actividad ROC",
            ]
        )
        mapping = current_mapping()
        catalog = project_categories()
        for row in ordered.iterator():
            group, label = entry_category(
                {
                    "project": row.project,
                    "service": row.service,
                    "tags": row.tags,
                },
                mapping,
                catalog,
            )
            cells = [
                row.project,
                row.client,
                row.description,
                row.task,
                row.user,
                row.group,
                "; ".join(row.tags),
                row.entry_type,
                "Sí" if row.billable else "No",
                row.entry_date.isoformat(),
                f"{row.duration_seconds / 3600:.6f}",
                row.month.strftime("%Y-%m"),
                row.service,
                row.entry_id,
                group,
                label,
            ]
            writer.writerow(
                [
                    "'" + value
                    if isinstance(value, str)
                    and value.startswith(("=", "+", "-", "@"))
                    else value
                    for value in cells
                ]
            )
        return response
    totals = rows.aggregate(
        seconds=Sum("duration_seconds"),
        people=Count("user_id", distinct=True),
        count=Count("pk"),
    )
    grouped = list(
        rows.values("user_id", "user")
        .annotate(seconds=Sum("duration_seconds"), entries=Count("pk"))
        .order_by("user")
    )
    for row in grouped:
        row["hours"] = row["seconds"] / 3600
        row["href"] = person_href(row["user_id"])
    services = list(
        rows.values("service")
        .annotate(seconds=Sum("duration_seconds"))
        .order_by("service")
    )
    for row in services:
        row["hours"] = row["seconds"] / 3600
    days = [start + timedelta(days=i) for i in range(end.day)]
    daily_rows = (
        rows.values(
            "user_id",
            "user",
            "project",
            "client",
            "service",
            "billable",
            "entry_date",
        )
        .annotate(seconds=Sum("duration_seconds"))
        .order_by("user", "project", "billable")
    )
    matrix = {}
    for item in daily_rows:
        key = tuple(
            item[field]
            for field in (
                "user_id",
                "user",
                "project",
                "client",
                "service",
                "billable",
            )
        )
        record = matrix.setdefault(
            key,
            {
                "user": item["user"],
                "href": person_href(item["user_id"]),
                "project": item["project"],
                "client": item["client"],
                "service": item["service"],
                "billable": item["billable"],
                "seconds": 0,
                "daily": {},
            },
        )
        record["seconds"] += item["seconds"]
        record["daily"][item["entry_date"]] = item["seconds"] / 3600
    matrix_rows = list(matrix.values())
    for item in matrix_rows:
        item["hours"] = item["seconds"] / 3600
        item["days"] = [item["daily"].get(day) for day in days]
    if request.GET.get("formato") == "matriz_csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="capacidad-roc-{month}.csv"'
        )
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(
            [
                "Recurso",
                "Proyecto",
                "Cliente",
                "Servicio",
                "Facturable",
                "Total mes",
            ]
            + [day.isoformat() for day in days]
        )
        for item in matrix_rows:
            values = [
                item["user"],
                item["project"],
                item["client"],
                item["service"],
                "Sí" if item["billable"] else "No",
                item["hours"],
                *[value if value is not None else "" for value in item["days"]],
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
        return response
    matrix_page = Paginator(matrix_rows, size).get_page(
        request.GET.get("matriz_pagina")
    )
    page = Paginator(ordered, size).get_page(request.GET.get("pagina"))
    for row in page:
        row.hours = row.duration_seconds / 3600
        row.person_href = person_href(row.user_id)
    query = request.GET.copy()
    query.pop("pagina", None)
    query.pop("formato", None)
    matrix_query = query.copy()
    matrix_query.pop("matriz_pagina", None)
    tabs = []
    for key, label in (
        ("matriz", "Matriz diaria"),
        ("recursos", "Por recurso"),
        ("registros", "Registros"),
    ):
        params = matrix_query.copy()
        params["vista"] = key
        tabs.append(
            {"key": key, "label": label, "href": "?" + params.urlencode()}
        )
    return render(
        request,
        "pages/roc_capacity.html",
        {
            "active": "operativa",
            "run": run,
            "month": month,
            "error": error,
            "person": person,
            "search": search,
            "billable_filter": billable,
            "view_tab": tab,
            "table_size": size,
            "table_order": order,
            "tabs": tabs,
            "reset_href": "?mes=" + month,
            "person_name": person_name,
            "people_back": "?" + back_params.urlencode(),
            "service": service,
            "people_options": people_options,
            "service_options": service_options,
            "team_month": monthly_summary(month)
            if not any((person, service, search, billable, category))
            else None,
            "hours": (totals["seconds"] or 0) / 3600,
            "totals": totals,
            "people": grouped,
            "days": days,
            "matrix": matrix_page,
            "matrix_query": matrix_query.urlencode(),
            "services": services,
            "entries": page,
            "query": query.urlencode(),
        },
    )

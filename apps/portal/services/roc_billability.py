"""Facturabilidad exclusiva del grupo ROC persistido y capacidad confirmada."""

from dataclasses import replace

from django.db.models import Sum

from apps.portal.schemas import MonthFacturability, SpecialtyRow
from apps.portal.services.facturability import combine_months
from apps.portal.services.roc_monthly_capacity import (
    capacity_entries,
    monthly_summary,
)
from core.utils.numbers import round_half_up_int


def selected(request):
    """ROC explícito, incluso ante parámetros mezclados."""
    return request.GET.get("roles") == "1" and any(
        value.strip().upper() == "ROC" for value in request.GET.getlist("rol")
    )


def month_metric(month):
    """Solo Billable: AER fijo y resto variable, sin omitir registros."""
    data = monthly_summary(month)
    capacity = data["capacity"] or 0
    person_hours = (data["working_days"] or 0) * (data["hours_per_day"] or 0)
    totals = {}
    for row in (
        capacity_entries(month).filter(billable=True)
        .values("project", "service")
        .annotate(seconds=Sum("duration_seconds"))
    ):
        prefix = row["project"].upper().split(".")[0]
        service = prefix if prefix in {"AER", "TYM", "IXB"} else row["service"]
        totals[service] = totals.get(service, 0) + row["seconds"] / 3600
    fixed = totals.pop("AER", 0)
    services = tuple(
        totals.pop(key, 0) for key in ("TYM", "IXB", "SAAS", "RAAS")
    )
    other = sum(totals.values())
    variable = sum(services) + other
    remaining = max(capacity - fixed, 0)
    free = capacity - fixed - variable
    ready = data["capacity"] is not None and data["actual"] is not None

    def pct(value, base):
        return round(value / base * 100, 2) if ready and base else None

    def hc(value):
        return round_half_up_int(value / person_hours) if person_hours else 0

    labels = (
        "Enero",
        "Febrero",
        "Marzo",
        "Abril",
        "Mayo",
        "Junio",
        "Julio",
        "Agosto",
        "Septiembre",
        "Octubre",
        "Noviembre",
        "Diciembre",
    )
    index = int(month[5:]) - 1
    global_percent = pct(fixed + variable, capacity)
    return MonthFacturability(
        month=month,
        label=labels[index],
        short_label=labels[index][:3],
        person_hours=person_hours,
        capacity=capacity,
        fixed_hours=fixed,
        fixed_percent=pct(fixed, capacity),
        fixed_hc=hc(fixed),
        variable_capacity=remaining,
        variable_hours=variable,
        variable_percent=pct(variable, remaining),
        variable_hc=hc(variable),
        service_hours=services,
        other_hours=other,
        free_hours=free,
        free_fte=hc(free),
        global_percent=global_percent,
        bar_height=min(100, max(0, (global_percent or 0) / 110 * 100)),
        resources=data["resources"] or 0,
        error=""
        if ready
        else "Falta capacidad o importación ROC para este mes.",
        notice="Grupo ROC: solo horas Billable y capacidad mensual confirmada."
        + (f" Corte parcial: {data['cut']}." if data["partial"] else ""),
    )


def context(request, period, *, specialty=False):
    """Las dos pantallas comparten exactamente las mismas métricas ROC."""
    from apps.portal import views
    from apps.portal.services.facturability_loader import MonthSources

    comparison = (
        views.parse_specialty_range(
            {
                "desde": request.GET.get(
                    "especialidad_desde", request.GET.get("desde", "")
                ),
                "hasta": request.GET.get(
                    "especialidad_hasta", request.GET.get("hasta", "")
                ),
            },
            views.timezone.localdate(),
        )
        if specialty
        else []
    )
    keys = comparison or (
        list(period.months)
        if specialty
        else views.year_months(period.end_month)
    )
    months = [month_metric(key) for key in keys]
    chosen = [row for row in months if comparison or row.month in period.months]
    label = (
        f"{comparison[0]} a {comparison[-1]}" if comparison else period.label
    )
    metric = combine_months(chosen, label, label)
    if any(row.error for row in chosen):
        metric = replace(metric, global_percent=None)
    _, options = views._role_scope(
        request,
        [
            MonthSources(
                period.end_month,
                {
                    "areas": [
                        {"area": name}
                        for name in ("ARQ", "BA", "DEV", "QA", "SM", "ROC")
                    ]
                },
            )
        ],
        include_roc=True,
    )
    result = dict(
        months=months,
        selected=metric,
        first=months[0],
        in_period=period.months,
        audit_months=keys,
        published_months=[],
        capacity_exclusions=[],
        errors=[row for row in months if row.error],
        no_roster="",
        role_options=options,
        roc_source=True,
        aer_comparison=None,
    )
    if specialty:
        row = SpecialtyRow(
            "ROC",
            metric.resources,
            metric.capacity,
            metric.fixed_hours,
            metric.fixed_percent,
            metric.variable_hours,
            metric.variable_percent,
            metric.free_fte,
            metric.fixed_hc,
            metric.variable_hc,
        )
        result.update(
            specialties=[row],
            headcount=metric.resources,
            dev_free=None,
            specialty_quarters=[],
            quarterly_specialties=[],
            specialty_chart_months=[
                dict(
                    month=m.month,
                    label=m.short_label,
                    fixed=m.fixed_hc,
                    variable=m.variable_hc,
                    free=m.free_fte,
                    roles={"ROC": m.free_fte},
                )
                for m in months
            ],
            error=" · ".join(m.error for m in chosen if m.error),
            comparison_from=keys[0],
            comparison_to=keys[-1],
            comparison_active=bool(comparison),
            comparison_invalid=False,
            comparison_latest=views.timezone.localdate().strftime("%Y-%m"),
            comparison_reset="?roles=1&rol=ROC",
            picker_active_kind="rango" if comparison else period.kind,
        )
    return result


def audit_month(month):
    """Desglose ROC de la misma base y marca Billable que el indicador."""
    from collections import defaultdict

    from apps.portal.models import RocClockifyImport

    run = RocClockifyImport.objects.order_by("-imported_at", "-pk").first()
    if not run or not (
        run.start_date.isoformat()[:7] <= month <= run.end_date.isoformat()[:7]
    ):
        return {"ok": False, "error": "Falta importar ROC para este mes."}
    groups = (
        capacity_entries(month)
        .values("user_id", "user", "project", "service", "billable")
        .annotate(seconds=Sum("duration_seconds"))
    )
    people = {}
    projects, excluded = [], []
    for group in groups:
        person = people.setdefault(
            group["user_id"],
            {
                "name": group["user"],
                "role": "ROC",
                "estimated": None,
                "registered": 0,
                "counted_hours": 0,
                "counted_services": defaultdict(float),
            },
        )
        value = group["seconds"] / 3600
        prefix = group["project"].upper().split(".")[0]
        service = (
            prefix if prefix in {"AER", "TYM", "IXB"} else group["service"]
        )
        row = {
            "name": person["name"],
            "role": "ROC",
            "project": group["project"],
            "service": service or "Sin clasificar",
            "hours": value,
        }
        person["registered"] += value
        if group["billable"]:
            person["counted_hours"] += value
            person["counted_services"][row["service"]] += value
            projects.append({**row, "kind": "Clockify · Billable"})
        else:
            excluded.append({**row, "reason": "No facturable en Clockify"})
    return {
        "ok": True,
        "month": month,
        "synced_at": run.imported_at.isoformat(),
        "people": sorted(people.values(), key=lambda row: row["name"]),
        "projects": projects,
        "excluded": excluded,
        "can_edit": False,
        "published_summary": None,
        "roc_source": True,
        "source_notice": (
            "Grupo ROC. Solo Billable suma al indicador. "
            "La capacidad mensual es del equipo; no se asigna capacidad "
            "individual a partir de registros."
        ),
    }

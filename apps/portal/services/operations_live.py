"""Lectura operativa coherente: plantilla, calendario y Clockify compartidos."""

from calendar import monthrange
from datetime import date

from django.utils import timezone

from apps.portal.services.capacity_cutoff import cutoff_for
from apps.portal.services.holidays import count_business_days


def report_day(month):
    """Último día del periodo con el corte explícito si está configurado."""
    first = date.fromisoformat(month + "-01")
    last = date(first.year, first.month, monthrange(first.year, first.month)[1])
    cutoff = cutoff_for(month)
    return min(last, timezone.localdate(), cutoff.date() if cutoff else last)


def person_capacity(person, month, workday=8):
    """Horas hábiles transcurridas dentro de la vigencia conocida."""
    from datetime import timedelta

    first = date.fromisoformat(month + "-01")
    last = report_day(month)
    if "capacidadFechas" in person:
        from apps.portal.services.holidays import mexican_holidays

        holidays = mexican_holidays(first.year)
        days = [date.fromisoformat(d) for d in person["capacidadFechas"]]
        return min(
            person["capacidadHoras"],
            sum(
                first <= d <= last and d.weekday() < 5 and d not in holidays
                for d in days
            )
            * workday,
        )
    end = min(
        last, date.fromisoformat(person.get("capacidadFin") or last.isoformat())
    )
    joined = max(
        first,
        date.fromisoformat(person.get("capacidadInicio") or first.isoformat()),
    )
    if joined > end:
        return 0
    active = count_business_days(month, end)
    if joined > first:
        active -= count_business_days(month, joined - timedelta(days=1))
    return min(person["capacidadHoras"], active * workday)


def team_at_report_day(team):
    """Presenta capacidad transcurrida sin cambiar el inventario mensual."""
    month = team["mes"]
    if month < "2026-11":
        return team
    people = [
        {**p, "capacidadHoras": person_capacity(p, month, team["jornada"])}
        for p in team["personas"]
    ]
    for p in people:
        p["sobreJornada"] = p["total"] > p["capacidadHoras"]
    base = sum(p["capacidadHoras"] for p in people)
    summary = {
        **team["resumen"],
        "base": round(base, 2),
        "saldo": round(base - team["resumen"]["registradas"], 2),
        "sobreJornada": sum(p["sobreJornada"] for p in people),
        "utilizacion": round(team["resumen"]["registradas"] / base * 100, 2)
        if base
        else None,
    }
    return {
        **team,
        "personas": people,
        "resumen": summary,
        "capacity_through": report_day(month).isoformat(),
    }


def live_gse(gse, month, reader):
    """Reemplaza solo las cinco áreas operativas; ROC y cierres no cambian."""
    from apps.capacidad.services.team_capacity import build_team_capacity
    from apps.datastore.models import ClockifyMonthSync
    from apps.portal.services.facturability import OPERATIONAL_KEYS, role_key
    from apps.portal.services.roster import apply_roster

    if (
        month < "2026-11"
        or not ClockifyMonthSync.objects.filter(month=month + "-01").exists()
    ):
        return gse
    team = build_team_capacity(reader, month)
    people = [
        {
            "nombre": p["nombre"],
            "rol": p["rol"],
            "capacidad_horas": person_capacity(p, month),
        }
        for p in team["personas"]
    ]
    by_name = {p["nombre"]: p["rol"] for p in team["personas"]}
    others = [
        p
        for p in gse.get("plantilla", [])
        if role_key(p.get("rol", "")) not in OPERATIONAL_KEYS
    ]
    detail = [
        r
        for r in gse.get("detalle", [])
        if role_key(r.get("area", "")) not in OPERATIONAL_KEYS
    ]
    for row in team["filas"]:
        service = row["idProyecto"].split(".", 1)[0].upper()
        service = (
            service
            if service in {"AER", "TYM", "IXB", "RAAS", "SAAS"}
            else "OTROS"
        )
        for field, label in (
            ("facturables", "Facturable"),
            ("noFacturables", "No facturable"),
        ):
            if row[field]:
                detail.append(
                    {
                        "recurso": row["nombre"],
                        "area": by_name[row["nombre"]],
                        "servicio": service,
                        "horas": row[field],
                        "categorias": [label],
                    }
                )
    result = apply_roster(
        {
            **gse,
            "detalle": detail,
            "plantilla": others + people,
            "capacidadInicial": True,
        },
        others + people,
    )
    result["installed_live"] = True
    if team.get("workforce"):
        result["workforce"] = team["workforce"]
    return result


def capacity_category(row):
    """Clasificación compartida por el resumen y su enlace al detalle."""
    from apps.gse.services.cells import norm
    from apps.portal.services.eva_azure_source import BUSINESS_ID

    project = row.get("idProyecto") or row.get("proyecto") or "Sin nombre"
    text = norm(project + " " + row.get("proyecto", ""))
    concept = norm(row.get("concepto") or "")
    return (
        "Administrativas"
        if "administrativ" in text
        else "Improvement"
        if "internal improvement" in text
        or "continuous improvement" in text
        or "continuos improvement" in text
        or "mejora continua" in text
        else "Vacaciones"
        if "vacacion" in text or "vacation" in text
        else "Sin Asignación"
        if "sin asignacion" in text or "unassigned" in text
        else "Internos"
        if concept == "interno"
        else "Proyectos"
        if concept == "proyecto" or BUSINESS_ID.match(project.upper())
        else "Internos"
    )


def capacity_categories(team):
    """Distribuye horas por proyecto/actividad, sin cambiar el total."""
    labels = (
        "Proyectos",
        "Administrativas",
        "Improvement",
        "Vacaciones",
        "Internos",
        "Sin Asignación",
    )
    groups = {label: {"hours": 0.0, "projects": {}} for label in labels}
    for row in team["filas"]:
        hours = row["total"]
        if not hours:
            continue
        project = row.get("idProyecto") or row.get("proyecto") or "Sin nombre"
        category = capacity_category(row)
        group = groups[category]
        group["hours"] += hours
        group["projects"][project] = group["projects"].get(project, 0.0) + hours
    return [
        {
            "label": label,
            "hours": round(group["hours"], 2),
            "projects": [
                {"name": name, "hours": round(value, 2)}
                for name, value in sorted(group["projects"].items())
            ],
        }
        for label, group in groups.items()
    ]


def eva_insights(projects):
    """Desviación por servicio y pendientes rojos de Azure disponibles."""
    from statistics import mean

    delays = []
    quality = []
    for p in projects:
        if getattr(p, "deviation_days", None) is not None:
            delays.append(
                {
                    "id": p.project_id,
                    "service": p.service,
                    "days": p.deviation_days,
                }
            )
        if not getattr(p, "azure_pending", True):
            count = sum(stage.pending for stage in p.stages if stage.alert)
            if count:
                quality.append(
                    {
                        "id": p.project_id,
                        "service": p.service,
                        "open_items": count,
                    }
                )
    return {
        "delay_projects": delays,
        "delay_services": [
            {
                "service": s,
                "days": round(
                    mean(r["days"] for r in delays if r["service"] == s), 1
                ),
            }
            for s in sorted({r["service"] for r in delays})
        ],
        "quality_projects": quality,
        "quality_partial": any(
            getattr(p, "azure_pending", True) for p in projects
        ),
        "open_items": None
        if not quality
        and any(getattr(p, "azure_pending", True) for p in projects)
        else sum(r["open_items"] for r in quality),
    }


def renewal_insights(projects):
    """Renovaciones con la misma población completa de la tarjeta EVA 3."""
    return {
        "renewal_projects": [
            {"id": p.project_id, "service": p.service, "days": p.renewal_days}
            for p in projects
            if p.renewal_days is not None and p.renewal_days <= 30
        ]
    }

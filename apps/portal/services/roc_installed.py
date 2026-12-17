"""Adapta ROC al componente de capacidad instalada sin cambiar su población."""

from collections import defaultdict
from datetime import date
from types import SimpleNamespace

from apps.capacidad.exceptions import CapacityError
from apps.capacidad.services.capacity_text import normalize_capacity_text
from apps.capacidad.services.team_capacity import (
    CONCEPT_BY_NAME,
    INTERNAL_ID,
    concept_fields,
    read_team,
)
from apps.datastore.models import SheetSnapshot
from apps.portal.services.capacity_roster import (
    project_identity,
    project_metadata,
)
from apps.portal.services.roc_monthly_capacity import (
    capacity_entries,
    monthly_summary,
)


def installed_roc(month, category=""):
    """Datos ROC para matriz, tarjetas y detalle compartidos con instalada."""
    summary = monthly_summary(month)
    if not summary or summary["actual"] is None or summary["capacity"] is None:
        return {
            "ok": False,
            "error": "Falta la importación o capacidad ROC de este mes.",
        }
    hr = summary.get("workforce")
    snapshot = (
        SheetSnapshot.objects.filter(name="Bandas/rol").first()
        if not hr
        else None
    )
    reader = SimpleNamespace(
        sheet_exists=lambda name: name == "Bandas/rol" and snapshot is not None,
        read_values=lambda name: snapshot.rows if snapshot else [],
    )
    try:
        if hr:
            from apps.portal.services.roc_workforce import roster as hr_roster

            roster = [
                {
                    "nombre": p["name"],
                    "clockifyId": p["clockify_id"],
                    "rol": p["role"],
                    "banda": p["band"],
                }
                for p in hr_roster(month)
            ]
        else:
            roster = read_team(reader, month)
    except CapacityError:
        roster = []
    by_id = {p["clockifyId"]: p for p in roster if p["clockifyId"]}
    by_name = {normalize_capacity_text(p["nombre"]): p for p in roster}
    metadata = project_metadata()
    people, matrix = {}, {}
    if hr:
        people = {
            p["clockifyId"] or "hr:" + p["nombre"]: {
                **p,
                "capacidadHoras": summary["working_days"]
                * summary["hours_per_day"],
                "total": 0,
                "facturables": 0,
                "noFacturables": 0,
            }
            for p in roster
        }
    from apps.portal.services.roc_consumption import (
        GROUPS,
        current_mapping,
        entry_category,
        filter_category,
        project_categories,
    )

    mapping = current_mapping()
    catalog = project_categories()
    entries = filter_category(capacity_entries(month), category)
    for entry in entries.iterator():
        meta = (
            by_id.get(entry.user_id)
            or by_name.get(normalize_capacity_text(entry.user))
            or {}
        )
        base = people.setdefault(
            entry.user_id,
            {
                "nombre": entry.user,
                "clockifyId": entry.user_id,
                "rol": meta.get("rol", "—"),
                "banda": meta.get("banda", "—"),
                "capacidadHoras": summary["working_days"]
                * summary["hours_per_day"],
                "total": 0,
                "facturables": 0,
                "noFacturables": 0,
            },
        )
        hours = entry.duration_seconds / 3600
        base["total"] += hours
        base["facturables" if entry.billable else "noFacturables"] += hours
        group, label = entry_category(
            {
                "project": entry.project,
                "service": entry.service,
                "tags": entry.tags,
            },
            mapping,
            catalog,
        )
        key = (
            entry.user_id,
            entry.project_id or entry.project,
            entry.billable,
            group,
            label,
        )
        identity = project_identity(entry.project, metadata)
        concept = (
            "Interno"
            if INTERNAL_ID.search(entry.project)
            else CONCEPT_BY_NAME.get(
                normalize_capacity_text(entry.project),
                "Proyecto" if "." in entry.project else "",
            )
        )
        row = matrix.setdefault(
            key,
            {
                **base,
                **concept_fields(concept),
                "idProyecto": entry.project,
                "proyecto": identity.get("project_title") or entry.client,
                "dm": identity.get("manager", ""),
                "inicio": "",
                "fin": "",
                "servicio": entry.service,
                "categoriaROC": group + ":" + label,
                "categoria": label,
                "total": 0,
                "facturable": "Facturable"
                if entry.billable
                else "No Facturable",
                "daily": defaultdict(float),
            },
        )
        day = entry.entry_date.isoformat()
        row["inicio"] = min(row["inicio"] or day, day)
        row["fin"] = max(row["fin"] or day, day)
        row["total"] += hours
        row["daily"][day] += hours
    import calendar

    days = [
        date(int(month[:4]), int(month[5:]), n).isoformat()
        for n in range(
            1, calendar.monthrange(int(month[:4]), int(month[5:]))[1] + 1
        )
    ]
    return {
        "ok": True,
        **({"workforce": hr} if hr else {}),
        "roc": True,
        "mes": month,
        "jornada": summary["hours_per_day"],
        "diasHabiles": summary["working_days"],
        "dias": days,
        "personas": sorted(people.values(), key=lambda p: p["nombre"]),
        "filas": sorted(
            matrix.values(), key=lambda r: (r["nombre"], r["idProyecto"])
        ),
        "resumen": {"personas": summary["resources"]},
        "rocSummary": summary,
        "rocCategory": category,
        "rocCategories": [
            {"key": group + ":" + item, "label": label + " · " + item}
            for group, (label, items) in GROUPS.items()
            for item in items
        ],
        "ui": {
            "peopleLabel": "Recursos asignados",
            "baseNote": "Calendario ROC confirmado",
            "notes": (
                f"Grupo ROC · corte {summary['cut']}. "
                "Comida excluida. "
                f"Capacidad confirmada: {summary['resources']} recursos × "
                f"{summary['working_days']} días × "
                f"{summary['hours_per_day']} h. "
                + (
                    f"Ajuste mensual: {summary['capacity_adjustment']:g} h. "
                    if summary.get("capacity_adjustment")
                    else ""
                )
                + (
                    hr["note"]
                    if hr
                    else "Rol y banda son metadatos; se excluyen residentes. "
                    "La base individual es una referencia del mes completo; "
                    "no reconstruye altas o bajas. Residentes excluidos."
                )
            ),
        },
    }

"""Clasificación exclusiva de las horas ROC acordada con Héctor."""

import re
from collections import defaultdict

from django.db.models import Count, Sum

from apps.datastore.models import SheetSnapshot
from apps.portal.services.roc_clockify import classify, service_map
from core.sheets.project_classification_archive import ARCHIVE_NAME
from core.utils.text import normalize_name

GROUPS = {
    "operation": ("Operación ROC", ("SaaS", "AER ROC", "ROC", "RaaS")),
    "internal": (
        "Carga operativa",
        (
            "Improvement",
            "No facturables",
            "Vacaciones",
            "Pre-Venta",
            "Internos",
            "Sin Asignación",
            "Administrativas",
        ),
    ),
    "support": ("Apoyo a otras áreas", ("TYM", "Dev", "Garantía")),
    "pending": (
        "Por revisar",
        (
            "Etiquetas en conflicto",
            "Servicio en conflicto",
            "Catálogo en conflicto",
            "Categoría sin equivalencia",
        ),
    ),
}
SERVICES = {
    "saas": "SaaS",
    "roc saas": "SaaS",
    "agentes autonomos": "SaaS",
    "aer": "AER ROC",
    "aer roc": "AER ROC",
    "roc aer": "AER ROC",
    "roc": "ROC",
    "soporte": "ROC",
    "raas": "RaaS",
    "roc raas": "RaaS",
}


def normalized(value):
    """Admite acentos, guiones y variantes de espacios en etiquetas."""
    return re.sub(r"[^a-z0-9]+", " ", normalize_name(str(value or ""))).strip()


ALIASES = {
    normalized(alias): label
    for label, aliases in {
        "Improvement": (
            "Continuos Improvement",
            "Continuous Improvement",
            "Internal Improvement",
            "Improvement",
            "Continuous Improvement Training",
            "Onboarding Training",
            "Mandatory Training",
            "Innovación y Desarrollo",
        ),
        "No facturables": ("No facturables", "No facturable"),
        "Vacaciones": ("Vacaciones", "Ausencia", "Incapacidad"),
        "Pre-Venta": (
            "Pre-Venta",
            "Preventa",
            "Pre-Ventas",
            "Pre Sales",
            "Commercial Activities",
        ),
        "Internos": ("Internos", "Interno", "Beecker Academy"),
        "Sin Asignación": (
            "Sin Asignación",
            "Incidentes de servicios",
            "Unassigned",
            "Internal Tools and Support",
        ),
        "Administrativas": (
            "Administrativas",
            "Administrative Activities",
            "Administrativo",
            "No Laborable / Feriado",
            "Quality Assurance",
        ),
    }.items()
    for alias in aliases
}
SUPPORT = {
    normalized(alias): label
    for label, aliases in {
        "TYM": ("TYM", "T&M", "TM"),
        "Garantía": ("Garantía",),
    }.items()
    for alias in aliases
}


def category(project, tags, service, catalog=None):
    """Una categoría por registro; Billable es una dimensión independiente."""
    labels = {
        ALIASES[tag] for raw in tags if (tag := normalized(raw)) in ALIASES
    }
    if not labels and normalized(project) in ALIASES:
        labels.add(ALIASES[normalized(project)])
    if len(labels) > 1:
        return "pending", "Etiquetas en conflicto"
    if labels:
        return "internal", next(iter(labels))
    if catalog and (result := catalog.get(project_key(project))):
        return result
    labels = {
        SUPPORT[tag] for raw in tags if (tag := normalized(raw)) in SUPPORT
    }
    if normalized(project) in SUPPORT:
        labels.add(SUPPORT[normalized(project)])
    # TYM también identifica el servicio en el código del proyecto. Sus
    # registros pueden llevar etiquetas de actividad (Monitoreo, Hora extra...).
    if re.match(r"^\s*TYM\.", str(project), re.IGNORECASE):
        labels.add("TYM")
    if len(labels) > 1:
        return "pending", "Etiquetas en conflicto"
    if labels:
        return "support", next(iter(labels))
    if label := SERVICES.get(normalized(service)):
        return "operation", label
    return "support", "Dev"


def project_key(value):
    """Identidad completa; conserva puntos y sufijos, sin matches parciales."""
    return " ".join(normalize_name(str(value or "")).split())


def project_categories():
    """Lee actividades del catálogo, sin usar presupuestos ni fechas."""
    sheet = SheetSnapshot.objects.filter(name=ARCHIVE_NAME).first()
    if not sheet or not isinstance(sheet.rows, list) or not sheet.rows:
        return {}
    columns = {normalized(c): i for i, c in enumerate(sheet.rows[0])}
    required = ("id proyecto", "operaciones", "tipo de proyecto")
    if not all(key in columns for key in required):
        return {}
    found = defaultdict(set)
    for row in sheet.rows[1:]:
        if not isinstance(row, list):
            continue
        values = [
            row[columns[key]] if len(row) > columns[key] else ""
            for key in required
        ]
        project, activity, kind = values
        key = project_key(project)
        if not key:
            continue
        activity, kind = normalized(activity), normalized(kind)
        if activity in ALIASES:
            result = ("internal", ALIASES[activity])
        elif activity in SUPPORT:
            result = ("support", SUPPORT[activity])
        elif activity in ("agentes autonomos", "saas"):
            result = ("operation", "SaaS")
        elif activity not in ("", "proyectos"):
            result = ("pending", "Categoría sin equivalencia")
        elif kind in ALIASES and ALIASES[kind] == "No facturables":
            result = ("internal", "No facturables")
        else:
            # También conserva una clasificación de proyecto facturable para
            # detectar duplicados contradictorios; no usa Billable del registro.
            result = None
        found[key].add(result)
    return {
        key: next(iter(values))
        if len(values) == 1
        else ("pending", "Catálogo en conflicto")
        for key, values in found.items()
    }


def current_mapping():
    """Servicios sólo clasifica; nunca aporta horas contratadas."""
    sheet = SheetSnapshot.objects.filter(name="Servicios").first()
    if not sheet:
        return None
    headers = {str(c).strip().casefold() for c in (sheet.rows or [[]])[0]}
    if not {"roc id", "service"}.issubset(headers):
        return None
    return service_map()


def entry_category(entry, mapping, catalog=None):
    """La hoja vigente prevalece sobre la clasificación de la importación."""
    service = (
        classify(entry["project"], mapping)
        if mapping is not None
        else entry.get("service", "")
    )
    result = category(
        entry["project"], entry.get("tags") or [], service, catalog
    )
    if result == ("support", "Dev") and mapping is not None:
        matches = {
            value
            for key, value in mapping.items()
            if re.search(
                r"(?<![\w.])" + re.escape(key) + r"(?![\w.])",
                entry["project"].upper(),
            )
        }
        if matches and ("" in matches or len(matches) > 1):
            return "pending", "Servicio en conflicto"
    return result


def consumption_summary(rows):
    """Agrupa segundos antes de convertir a horas; no suma subtotales."""
    mapping = current_mapping()
    catalog = project_categories()
    seconds, counts = defaultdict(int), defaultdict(int)
    for row in rows.values("project", "service", "tags").annotate(
        seconds=Sum("duration_seconds"), entries=Count("pk")
    ):
        key = entry_category(row, mapping, catalog)
        seconds[key] += row["seconds"] or 0
        counts[key] += row["entries"]
    groups = []
    for group, (label, items) in GROUPS.items():
        if group == "pending" and not any(
            counts[(group, item)] for item in items
        ):
            continue
        groups.append(
            {
                "key": group,
                "label": label,
                "hours": sum(seconds[(group, item)] for item in items) / 3600,
                "entries": sum(counts[(group, item)] for item in items),
                "items": [
                    {
                        "key": group + ":" + item,
                        "label": item,
                        "hours": seconds[(group, item)] / 3600,
                        "entries": counts[(group, item)],
                    }
                    for item in items
                ],
            }
        )
    return {
        "groups": groups,
        "total": sum(seconds.values()) / 3600,
        "service_source": "Servicios"
        if mapping is not None
        else "Importación ROC",
    }


def filter_category(rows, selected):
    """Filtra el detalle con la misma clasificación que el resumen."""
    valid = {
        group + ":" + item
        for group, (_, items) in GROUPS.items()
        for item in items
    }
    if not selected:
        return rows
    if selected not in valid:
        return rows.none()
    mapping = current_mapping()
    catalog = project_categories()
    ids = [
        row["entry_id"]
        for row in rows.values("entry_id", "project", "service", "tags")
        if ":".join(entry_category(row, mapping, catalog)) == selected
    ]
    return rows.filter(entry_id__in=ids)

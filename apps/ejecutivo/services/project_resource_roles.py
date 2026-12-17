"""Roles documented for the exact Azure project scope."""

import re

from django.conf import settings

from apps.datastore.models import EvaExtraction, EvaScopeSnapshot
from core.utils.text import normalize_name

ROLES = {
    "scrum master": "Scrum Master",
    "business analyst": "Business Analyst",
    "arquitecto": "Arquitecto",
    "desarrolladores": "Developer",
    "desarrollador": "Developer",
    "tester": "Tester",
    "testers": "Tester",
    "code reviewer": "Code Reviewer",
}


def enrich_resource_roles(project_id, rows):
    """Enrich unique recorded people without inferring budgets or roles."""
    if not settings.AZURE_STORE_ENABLED:
        return
    run = (
        EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .first()
    )
    if run is None:
        return
    blocks = list(
        EvaScopeSnapshot.objects.filter(
            source__extraction=run, project_id__iexact=project_id.strip()
        )[:2]
    )
    if len(blocks) != 1:
        return
    people = {normalize_name(r["nombre"]) for r in rows}
    candidates = {name: set() for name in people}
    for field, value in blocks[0].row.get("metadata", {}).items():
        role = ROLES.get(normalize_name(field))
        if not role or not isinstance(value, str):
            continue
        for person in re.split(r"[,;\n]|\s+y\s+", value):
            tokens = set(normalize_name(person).split())
            matches = [
                name
                for name in people
                if len(tokens) >= 2 and tokens <= set(name.split())
            ]
            if len(matches) == 1:
                candidates[matches[0]].add(role)
    for row in rows:
        roles = candidates.get(normalize_name(row["nombre"]), set())
        if len(roles) == 1 and (
            not row.get("posicion")
            or row["posicion"] == "Sin asignacion en Recursos"
        ):
            row["posicion"] = next(iter(roles))
            row["rolFuente"] = "Azure Summary"

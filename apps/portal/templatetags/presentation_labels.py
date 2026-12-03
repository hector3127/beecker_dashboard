"""Spanish presentation labels without altering source keys or filters."""

import re
from typing import Any

from django import template

register = template.Library()


@register.filter
def role_label(value):
    """Abrevia roles conocidos al mostrar, sin modificar sus claves."""
    import unicodedata

    text = str(value or "").strip()
    key = re.sub(
        r"[\s_-]+",
        "",
        "".join(
            c
            for c in unicodedata.normalize("NFD", text)
            if not unicodedata.combining(c)
        ).casefold(),
    )
    labels = {
        "dev": "DEV",
        "developer": "DEV",
        "desarrollador": "DEV",
        "arq": "ARQ",
        "arquitecto": "ARQ",
        "architect": "ARQ",
        "qa": "QA",
        "tester": "QA",
        "testing": "QA",
        "ba": "BA",
        "businessanalyst": "BA",
        "analistadenegocio": "BA",
        "sm": "SM",
        "scrummaster": "SM",
        "roc": "ROC",
        "dm": "DM",
        "deliverymanager": "DM",
    }
    return labels.get(key, text or "—")


@register.filter
def short_name(value):
    """Nombre compacto, manteniendo el nombre completo en el título HTML."""
    parts = str(value or "").split()
    return (
        " ".join([parts[0], parts[-2]]) if len(parts) >= 3 else str(value or "")
    )


@register.filter
def commercial_stage(value: Any) -> Any:
    """Traduce una etapa comercial conocida al espanol."""
    original = str(value or "")
    clean = re.sub(r"\s*\(Pipeline\)\s*$", "", original, flags=re.I).strip()
    labels = {
        "closed won": "Ganada",
        "closed won: pending docs": "Ganada · documentación pendiente",
        "closed lost": "Perdida",
        "proposal sent": "Propuesta enviada",
        "discovery": "Diagnóstico",
        "intent": "Intención",
        "negotiation": "Negociación",
        "contract sent": "Contrato enviado",
        "qualified": "Calificada",
        "appointment scheduled": "Reunión programada",
    }
    return labels.get(clean.casefold(), clean)

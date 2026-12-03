"""Collections whose owner is the dashboard database after cutover."""

from typing import Any

from apps.aer.constants import MANUAL_SHEETS

PROJECT_COLLECTIONS = {
    **{name: "aer" for name in MANUAL_SHEETS},
    "IXS_Cliente_Contactos": "ixs",
    "IXS_Cliente_Info": "ixs",
    "IXS_Cliente_Gobierno": "ixs",
    "IXS_Cliente_Documentos": "ixs",
    "IXS_Acciones": "ixs",
    "IXS_Acciones_Partes": "ixs",
    "IXS_Planeacion": "ixs",
    "Comunicados": "communication",
}
AI_COLLECTIONS = {
    "IXS_IA_Analisis": "analysis",
    "IXS_IA_Memoria": "memory",
    "IXS_IA_Minutas": "minutes",
    "IXS_IA_Carpetas": "drive",
    "AER_IA_Analisis": "analysis",
    "AER_IA_Resumenes": "summary",
    "AER_IA_Minutas": "minutes",
    "AER_IA_Minutas_Config": "configuration",
    "AER_Acciones_BeeckerCliente": "actions",
}
COLLECTIONS = {**PROJECT_COLLECTIONS, **AI_COLLECTIONS}


def dependencies(kind: str, parameters: dict[str, Any]) -> set[str]:
    """Changes to minutes must not invalidate billability or financial costs."""
    if kind == "project_ixs":
        section = parameters.get("section")
        if section == "resources":
            return set()
        if section == "plan":
            return {"IXS_Planeacion"}
        if section == "communications":
            return {"Comunicados"}
        return {n for n in PROJECT_COLLECTIONS if n.startswith("IXS_")}
    if kind in {
        "project_aer",
        "project_base",
        "portfolio",
        "executive",
        "executive_summary",
        "ops_page",
        "manager_base",
        "manager_extra",
        "account",
        "account_opps",
    }:
        return set(MANUAL_SHEETS)
    return set()

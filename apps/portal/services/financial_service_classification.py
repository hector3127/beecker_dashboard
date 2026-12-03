"""Operational classifications confirmed by Finance, without source rewrites."""

import re

from core.utils.text import normalize_name


def operational_service(
    service: object, project: object = "", opportunity: object = ""
) -> str:
    """Apply confirmed exceptions without rewriting the commercial source."""
    pid = str(project or "").strip().upper()
    sale = str(opportunity or "").strip().upper()
    if pid == "AER.NEM.003" and (not sale or sale == "NEM-MX-AER-009"):
        return "RPA Cells"
    if re.match(r"^GPO\.006(?:$|[_.\s-])", pid):
        return "SaaS"
    if re.match(r"^GPO\.007(?:$|[_.\s-])", pid):
        return "RPA Bots"
    return str(service or "").strip()


def travel_reimbursement(project: object) -> bool:
    """PepsiCo travel reimbursement is outside the operating-margin scope."""
    return normalize_name(str(project or "")).strip() == "viaticos"

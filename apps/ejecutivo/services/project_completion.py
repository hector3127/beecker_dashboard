"""Evidencia de finalización para el detalle de un bloque IXB/RaaS."""

from datetime import date

from apps.ejecutivo.services.ixb_rules import (
    COMPLETED_STATES,
    HISTORY_FINISH_COLUMNS,
    HISTORY_START_COLUMNS,
    SUSPENDED_STATES,
    is_active_period,
    read_history_date,
    read_history_id,
    read_history_status,
)


def project_completion(rows, project_id: str, today: date):
    """Completed o END explícito; nunca sólo una fecha de Deployment."""
    exact = [
        r
        for r in rows
        if read_history_id(r).casefold() == project_id.casefold()
    ]
    if any(
        read_history_status(r) in SUSPENDED_STATES
        and is_active_period(
            read_history_date(r, HISTORY_START_COLUMNS),
            read_history_date(r, HISTORY_FINISH_COLUMNS),
            today,
        )
        for r in exact
    ):
        return None
    candidates = []
    for row in exact:
        status = read_history_status(row)
        marker = str(row.get("") or "").strip().upper()
        explicit = status in COMPLETED_STATES
        if not explicit and not (marker == "END" and status == "DEPLOYMENT"):
            continue
        finish = read_history_date(row, HISTORY_FINISH_COLUMNS)
        if explicit and finish is None:
            finish = read_history_date(row, HISTORY_START_COLUMNS)
        if finish and finish < today:
            candidates.append((finish, "Completed" if explicit else "END"))
    if not candidates:
        return None
    finish, evidence = max(candidates)
    # Una reanudación posterior invalida el cierre previo del mismo bloque.
    if any(
        (start := read_history_date(r, HISTORY_START_COLUMNS))
        and finish < start <= today
        and read_history_status(r) not in COMPLETED_STATES
        and "EST" not in read_history_status(r)
        for r in exact
    ):
        return None
    return {
        "closed": True,
        "date": finish.isoformat(),
        "source": "Historico_Proyectos",
        "evidence": evidence,
    }

"""Classify investment without changing its records, tags or hours."""

from collections import defaultdict

from apps.datastore.models import ClockifyTimeEntry
from apps.portal.services.investment import NO_AREA
from apps.portal.services.workforce_capacity import (
    DEPARTMENTS,
    assignment,
    signature,
)
from apps.profitability.workforce import key
from apps.profitability.workforce_directory import WorkforceDirectory
from core.exceptions import DashboardError


def specialty(person, observed):
    """Current HR reference, as this accumulated view used current roles."""
    if person is None or observed is None:
        return ""
    periods = [p for p in person.periods.all() if p.present]
    current = [
        p
        for p in periods
        if p.current
        and p.start <= observed
        and (p.end is None or observed <= p.end)
    ]
    if len(current) == 1:
        period, day = current[0], observed
    elif current:
        return ""
    else:
        ended = [p for p in periods if p.end and p.end <= observed]
        latest = max((p.end for p in ended), default=None)
        last = [p for p in ended if p.end == latest]
        if len(last) != 1:
            return ""
        period, day = last[0], latest
    department, _ = assignment(period, person.changes.all(), day)
    return DEPARTMENTS.get(key(department), department)


def classify(investment):
    """Use entry identities and the observed HR specialty reference."""
    initial = signature()
    directory = WorkforceDirectory()
    records = (
        investment.get("records", []) if investment.get("complete") else []
    )
    identities = defaultdict(set)
    for entry_id, uid in ClockifyTimeEntry.objects.filter(
        entry_id__in={r.get("entry_id") for r in records if r.get("entry_id")}
    ).values_list("entry_id", "user_id"):
        if uid:
            identities[entry_id].add(uid)
    available = bool(
        directory.source
        and directory.source.rows
        and not directory.source.error
    )
    pending = 0
    classified = []
    areas = {}
    for row in records:
        area = ""
        ids = identities.get(row.get("entry_id"), set())
        if available and len(ids) == 1:
            uid = next(iter(ids))
            if uid not in areas:
                areas[uid] = specialty(
                    directory.person(uid), directory.observed
                )
            area = areas[uid]
        if not area:
            pending += 1
        classified.append({**row, "specialty": area or NO_AREA})
    if signature() != initial:
        raise DashboardError(
            "Planilla Máster cambió durante la consulta; vuelve a consultar."
        )
    notice = (
        f"{pending} {'registro' if pending == 1 else 'registros'} "
        "sin especialidad confirmada en Planilla Máster; "
        "sus horas están incluidas en Sin especialidad."
        if pending
        else ""
    )
    return {**investment, "records": classified}, notice

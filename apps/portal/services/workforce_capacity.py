"""HR-owned capacity population; Clockify remains the source of consumption."""

import re
from calendar import monthrange
from collections import Counter
from datetime import date, timedelta

from django.conf import settings
from django.utils import timezone

from apps.capacidad.exceptions import CapacityError
from apps.portal.services.capacity_adjustments import PERMANENT
from apps.portal.services.holidays import mexican_holidays
from apps.profitability.models import SourceSnapshot, WorkforcePerson
from apps.profitability.workforce import key, source_name

# The same five execution areas as the existing operations capacity screen.
# ROC keeps its own persisted population and capacity report.
DEPARTMENTS = {
    "development": "Dev",
    "architecture": "Arq",
    "business analyst": "BA",
    "scrum master": "SM",
    "testing": "QA",
}
SEPARATE_DEPARTMENTS = {
    "roc",
    "delivery manager",
    "infrastructure",
    "pre sales",
    "pre-sales",
    "quality control",
}


class WorkforceRoster(list):
    """Existing list contract plus explicit provenance and exceptions."""

    def __init__(self, people, metadata):
        super().__init__(people)
        self.metadata = metadata


def enabled(month):
    """Cut over open months explicitly, leaving earlier approved cuts alone."""
    first = getattr(settings, "PLANILLA_CAPACITY_FROM_MONTH", "2026-12")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", first) or first < "2026-01":
        raise CapacityError(
            "PLANILLA_CAPACITY_FROM_MONTH requiere AAAA-MM desde 2026."
        )
    return bool(settings.PLANILLA_MASTER_SPREADSHEET_ID and month >= first)


def signature():
    """One small identity for prepared reports and cached capacity ranges."""
    source = SourceSnapshot.objects.filter(
        pk=source_name(settings.PLANILLA_MASTER_SPREADSHEET_ID)
    ).first()
    return {
        "schema": 1,
        "from_month": getattr(
            settings, "PLANILLA_CAPACITY_FROM_MONTH", "2026-12"
        ),
        "source": source.pk if source else "",
        "revision": source.revision if source else None,
        "fingerprint": source.fingerprint if source else "",
        "synced_at": source.synced_at.isoformat() if source else None,
        "error": source.error
        if source
        else "Planilla Máster pendiente de importar.",
    }


def assignment(period, changes, day):
    """Use effective movements within this employment spell only."""
    events = [
        c
        for c in changes
        if c.present
        and c.kind == "movement"
        and c.status == "effective"
        and c.effective
        and period.start <= c.effective
        and (period.end is None or c.effective <= period.end)
        # Older movements may use a broad "Operaciones" label. The current
        # tab owns the observed department for this open month; do not let
        # an older, less specific movement override its current assignment.
        and (not period.current or c.effective >= day.replace(day=1))
    ]
    before = [c for c in events if c.effective <= day]
    following = [c for c in events if c.effective > day]
    if before:
        latest = max(c.effective for c in before)
        values = {
            (c.department.strip(), c.job.strip())
            for c in before
            if c.effective == latest
        }
    elif following:
        earliest = min(c.effective for c in following)
        values = {
            (c.previous_department.strip(), c.previous_job.strip())
            for c in following
            if c.effective == earliest
        }
    elif period.current:
        # An observed current assignment is a monthly reference, not proof
        # of the department for past closed months or earlier employment.
        values = {(period.department.strip(), period.job.strip())}
    else:
        values = set()
    return next(iter(values)) if len(values) == 1 else ("", "")


def population(month, *, departments=None):
    """All evidenced employment days; missing rates never remove capacity."""
    roles = DEPARTMENTS if departments is None else departments
    initial = signature()
    source = SourceSnapshot.objects.filter(pk=initial["source"]).first()
    if source is None or not source.rows:
        raise CapacityError(
            "Falta importar Planilla Máster para calcular Capacidad."
        )
    observed = timezone.localtime(source.synced_at).date()
    first = date.fromisoformat(month + "-01")
    if first < observed.replace(day=1):
        raise CapacityError(
            "La plantilla histórica de Planilla requiere conciliación "
            "antes de recalcular este mes."
        )
    last = first.replace(day=monthrange(first.year, first.month)[1])
    dates = [first + timedelta(days=i) for i in range(last.day)]
    holidays = mexican_holidays(first.year)
    people = list(
        WorkforcePerson.objects.filter(
            source=source, present=True
        ).prefetch_related("periods", "changes")
    )
    ids = Counter(p.clockify_user_id for p in people if p.clockify_user_id)
    output, pending, excluded = [], [], []
    for person in people:
        periods = [
            p
            for p in person.periods.all()
            if p.present
            and p.start <= last
            and (p.end is None or p.end >= first)
        ]
        if not periods:
            continue
        changes = list(person.changes.all())
        eligible, uncertain, areas = [], [], set()
        latest = ("", "", "", None)
        for day in dates:
            covering = [
                p
                for p in periods
                if p.start <= day and (p.end is None or day <= p.end)
            ]
            if not covering:
                continue
            if len(covering) != 1:
                uncertain.append(day.isoformat())
                continue
            period = covering[0]
            department, job = assignment(period, changes, day)
            role = roles.get(key(department))
            if not department or (
                not role
                and key(department)
                not in (SEPARATE_DEPARTMENTS | set(DEPARTMENTS))
            ):
                uncertain.append(day.isoformat())
            elif role:
                eligible.append(day.isoformat())
                areas.add(role)
                latest = (department, job, role, period)
        if uncertain:
            pending.append(
                {
                    "name": person.name,
                    "reason": "Vigencia o departamento sin confirmar",
                    "days": uncertain,
                }
            )
        if not eligible:
            if not uncertain:
                excluded.append(
                    {
                        "name": person.name,
                        "department": periods[-1].department,
                        "reason": "Fuera del alcance de este equipo",
                    }
                )
            continue
        department, job, role, period = latest
        linked = bool(
            person.link_status == "matched"
            and person.clockify_user_id
            and ids[person.clockify_user_id] == 1
        )
        if not linked:
            pending.append(
                {
                    "name": person.name,
                    "reason": "Vínculo único con Clockify pendiente",
                }
            )
        if len(areas) > 1:
            pending.append(
                {
                    "name": person.name,
                    "reason": "Cambio de área durante el mes; "
                    "se muestra la última referencia",
                }
            )
        days = sum(
            date.fromisoformat(d).weekday() < 5
            and date.fromisoformat(d) not in holidays
            for d in eligible
        )
        # Keep explicitly approved capacity exclusions. HR employment and
        # participation in billable delivery capacity are different facts.
        override = (
            PERMANENT.get(key(person.name), {}) if departments is None else {}
        )
        hours = override.get("capacidad_horas", days * 8)
        if hours == 0 and days:
            excluded.append(
                {
                    "name": person.name,
                    "department": department,
                    "reason": "Exclusión de capacidad previamente confirmada; "
                    "empleo vigente en RH",
                }
            )
        output.append(
            {
                "id": "hr:" + str(person.pk),
                "clockify_id": person.clockify_user_id if linked else "",
                "name": person.name,
                "role": role,
                "band": period.band or "Pendiente",
                "capacity_hours": hours,
                "capacity_start": eligible[0],
                "capacity_end": eligible[-1],
                "capacity_dates": eligible,
                "identity_pending": not linked,
                "department": department,
                "job": job,
                "source_sheet": period.source_sheet,
                "source_row": period.source_row,
            }
        )
    if signature() != initial:
        raise CapacityError(
            "Planilla Máster cambió durante la consulta; vuelve a consultar."
        )
    return WorkforceRoster(
        output,
        {
            **initial,
            "name": "Planilla Máster",
            "observed_on": observed.isoformat(),
            "pending": pending,
            "excluded": excluded,
            "partial": bool(pending or source.error),
            "note": "Plantilla de las cinco áreas de ejecución según Planilla "
            "Máster. Vigencias por alta, baja y reingreso; departamento actual "
            "observado cuando no hay movimiento fechado. ROC conserva su "
            "reporte separado. Jornada, calendario y exclusiones de capacidad "
            "confirmadas se conservan. Horas de Clockify de lunes a viernes "
            "sin festivos, excepto Comida.",
        },
    )


def contains_day(person, day):
    """Shared check for rehires and gaps; old rosters retain their limits."""
    if "capacity_dates" in person:
        return day.isoformat() in person["capacity_dates"]
    return not (
        person.get("capacity_start")
        and day.isoformat() < person["capacity_start"]
        or person.get("capacity_end")
        and day.isoformat() > person["capacity_end"]
    )


def validate(roster):
    """Reject a report assembled across different HR observations."""
    metadata = getattr(roster, "metadata", None)
    if metadata and any(metadata.get(k) != v for k, v in signature().items()):
        raise CapacityError(
            "Planilla Máster cambió durante la consulta; vuelve a consultar."
        )

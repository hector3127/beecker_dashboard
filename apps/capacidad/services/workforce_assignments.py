"""HR reference for assignments; keep capacity arithmetic in its own service."""

from calendar import monthrange
from collections import defaultdict
from datetime import date

from django.utils import timezone

from apps.capacidad.constants import DEFAULT_RESOURCE_TYPE, NO_BAND
from apps.capacidad.exceptions import CapacityError
from apps.capacidad.services.capacity_text import (
    normalize_capacity_text as norm,
)
from apps.datastore.models import PersonAlias
from apps.portal.services.workforce_capacity import (
    DEPARTMENTS,
    assignment,
    signature,
)
from apps.profitability.models import SourceSnapshot, WorkforcePerson
from apps.profitability.workforce import key


def personnel(month):
    """All monthly HR employment, retaining this view's full personnel scope."""
    initial = signature()
    source = SourceSnapshot.objects.filter(pk=initial["source"]).first()
    if source is None or not source.rows or source.error:
        raise CapacityError("Falta una importación válida de Planilla Máster.")
    observed = timezone.localtime(source.synced_at).date()
    first = date.fromisoformat(month + "-01")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    if first < observed.replace(day=1):
        raise CapacityError(
            "La plantilla histórica de Planilla requiere conciliación "
            "antes de recalcular este mes."
        )
    imported = list(
        WorkforcePerson.objects.filter(
            source=source,
            present=True,
        ).prefetch_related("periods", "changes")
    )
    if not imported:
        raise CapacityError("Planilla Máster no tiene personas importadas.")
    grouped, by_id = defaultdict(list), defaultdict(list)
    for person in imported:
        grouped[norm(person.name)].append(person)
        if person.link_status == "matched" and person.clockify_user_id:
            by_id[person.clockify_user_id].append(person)
    people, aliases, pending = {}, {}, []
    for name, owners in grouped.items():
        base = {
            "nombre": owners[0].name,
            "banda": NO_BAND,
            "rol": "",
            "baja": False,
            "vigente": False,
            "tipo": DEFAULT_RESOURCE_TYPE,
        }
        people[name] = base
        if len(owners) != 1:
            pending.append(
                {"name": name, "reason": "Nombre ambiguo en Planilla Máster"}
            )
            continue
        person = owners[0]
        periods = [p for p in person.periods.all() if p.present]
        covering = [
            p
            for p in periods
            if p.start <= last and (p.end is None or p.end >= first)
        ]
        if not covering:
            base["baja"] = bool(periods)
            if not periods:
                pending.append(
                    {"name": person.name, "reason": "Vigencia sin confirmar"}
                )
            continue
        reference = max(min(p.end or last, last) for p in covering)
        current = [
            p
            for p in covering
            if p.start <= reference and (p.end is None or reference <= p.end)
        ]
        if len(current) != 1 or any(
            max(a.start, b.start, first)
            <= min(a.end or last, b.end or last, last)
            for i, a in enumerate(covering)
            for b in covering[i + 1 :]
        ):
            pending.append(
                {"name": person.name, "reason": "Vigencias superpuestas"}
            )
            continue
        period = current[0]
        department, job = assignment(period, person.changes.all(), reference)
        base.update(
            {
                "banda": period.band or NO_BAND,
                "rol": DEPARTMENTS.get(key(department), department),
                "puesto": job,
                "vigente": True,
                "source_sheet": period.source_sheet,
                "source_row": period.source_row,
            }
        )
        if not department or not job or not period.band:
            pending.append(
                {
                    "name": person.name,
                    "reason": "Puesto/área o banda sin confirmar",
                }
            )
    alias_candidates = defaultdict(set)
    for alias, uid in PersonAlias.objects.exclude(
        person__clockify_user_id=""
    ).values_list("key", "person__clockify_user_id"):
        owners = by_id.get(uid, [])
        if len(owners) != 1:
            continue
        target, alias = norm(owners[0].name), norm(alias)
        if (
            alias not in people
            and target in people
            and len(grouped[target]) == 1
        ):
            alias_candidates[alias].add(target)
    for alias, targets in alias_candidates.items():
        if len(targets) == 1:
            aliases[alias] = next(iter(targets))
        else:
            pending.append(
                {"name": alias, "reason": "Alias de persona ambiguo"}
            )
    metadata = {
        **initial,
        "name": "Planilla Máster",
        "observed_on": observed.isoformat(),
        "pending": pending,
        "partial": bool(pending),
        "note": "Referencia mensual de personal de Planilla Máster. "
        "Asignaciones, tipos y horas de Recursos; calendario y fórmulas "
        "originales, sin prorratear por fechas de alta o baja.",
    }
    return people, aliases, metadata


def validate(metadata):
    """Do not serve assignments combined with different HR revisions."""
    if any(metadata.get(k) != value for k, value in signature().items()):
        raise CapacityError("Planilla Máster cambió; vuelve a consultar.")

"""Monthly GSE personnel from HR; preserve native hour categorization."""

from collections import defaultdict
from dataclasses import replace
from datetime import date

from apps.capacidad.constants import MONTH_PATTERN
from apps.datastore.models import ClockifyMonthSync
from apps.datastore.services.stored_base import read_hour_records
from apps.gse.exceptions import GseError
from apps.gse.services.catalog import load_catalog
from apps.gse.services.cells import norm
from apps.gse.services.month_report import (
    AreaTotal,
    MonthTotals,
    add_record,
    close_area,
)
from apps.gse.services.roster import Person
from apps.portal.services.capacity_cutoff import (
    cutoff_for,
    seconds_at_cutoff,
    through_cutoff,
)
from apps.portal.services.workforce_capacity import (
    DEPARTMENTS,
    assignment,
    signature,
)
from apps.profitability.models import WorkforcePerson
from apps.profitability.workforce import key
from core.exceptions import DashboardError


def read_month(
    reader, month, selected_area="", *, billable=False, all_billable=False
):
    """Retain unclassified/out-of-tenure hours for explicit reconciliation."""
    from apps.datastore.models import ClockifyTimeEntry
    from apps.profitability.models import SourceSnapshot

    if not MONTH_PATTERN.fullmatch(month):
        raise GseError("Mes inválido.")
    stamp = signature()
    source = SourceSnapshot.objects.filter(pk=stamp["source"]).first()
    if source is None or not source.rows:
        raise GseError("Falta importar Planilla Máster.")
    if not ClockifyMonthSync.objects.filter(month=month + "-01").exists():
        raise GseError("El mes de Clockify no está sincronizado.")
    people = defaultdict(list)
    for p in WorkforcePerson.objects.filter(
        source=source, present=True, link_status="matched"
    ).prefetch_related("periods", "changes"):
        if p.clockify_user_id:
            people[p.clockify_user_id].append(p)
    catalog = load_catalog(reader)
    areas, pending = {}, {}
    totals_by_area = {}
    # No workday/Comida exclusion here: independent GSE retains its scope.
    records = read_hour_records(month, None)
    allowed = set(
        through_cutoff(
            ClockifyTimeEntry.objects.filter(month=month + "-01"), month
        ).values_list("entry_id", flat=True)
    )
    starts = dict(
        ClockifyTimeEntry.objects.filter(month=month + "-01").values_list(
            "entry_id", "start"
        )
    )
    for record in records:
        if record.record_id not in allowed or record.hours <= 0:
            continue
        day = date.fromisoformat(record.day)
        matches = people.get(record.user_id, [])
        area, band, departed, reason = "Por confirmar", "", False, ""
        if len(matches) == 1:
            person = matches[0]
            periods = [
                e
                for e in person.periods.all()
                if e.present
                and e.start <= day
                and (e.end is None or day <= e.end)
            ]
            if len(periods) == 1:
                period = periods[0]
                department, _ = assignment(
                    period, list(person.changes.all()), day
                )
                area = (
                    DEPARTMENTS.get(key(department), department)
                    or "Por confirmar"
                )
                band, departed = period.band, not period.current
                if area == "Por confirmar":
                    reason = "Departamento histórico pendiente"
            else:
                reason = "Horas fuera de vigencia o vigencias ambiguas"
        else:
            reason = "Vínculo único con Planilla pendiente"
        if reason:
            pending[(record.user_id, reason)] = {
                "persona": record.resource,
                "motivo": reason,
            }
        if selected_area and norm(area) != norm(selected_area):
            continue
        seconds = seconds_at_cutoff(
            {
                "start": starts.get(record.record_id, ""),
                "duration_seconds": round(record.hours * 3600),
            },
            cutoff_for(month),
        )
        if seconds <= 0:
            continue
        record = replace(record, hours=seconds / 3600)
        target = areas.setdefault(area, AreaTotal(area))
        totals = totals_by_area.setdefault(area, MonthTotals())
        add_record(
            record,
            Person(record.resource, area, departed, record.user_id, band),
            (catalog, target),
            totals,
            billable,
            all_billable,
        )
    for area in areas.values():
        close_area(area, catalog)
    if signature() != stamp:
        raise DashboardError("Planilla Máster cambió durante la consulta.")
    return {
        "ok": True,
        "mes": month,
        "areas": [a.to_json() for a in areas.values()],
        "detalle": [
            row
            for total in totals_by_area.values()
            for row in total.detail.values()
        ],
        "sinArea": sorted({p["persona"] for p in pending.values()}),
        "idsPendientes": [],
        "filtradoPorIDs": False,
        "catalogoAviso": catalog.error,
        "sinCatalogo": sorted(
            {
                p
                for total in totals_by_area.values()
                for p in total.missing_projects
            }
        ),
        "banda": None,
        "source": "Clockify local y Planilla Máster",
        "aviso": "Incluye las horas sin clasificación y fuera de vigencia "
        "para conciliación. No equivale a la capacidad de ejecución.",
        "workforce": {
            **stamp,
            "pending": list(pending.values()),
            "partial": bool(pending or source.error),
        },
    }

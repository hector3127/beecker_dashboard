"""HR bands for open financial months; existing tariffs remain external."""

import calendar
from collections import defaultdict
from datetime import date

from django.conf import settings

from apps.datastore.models import ClockifyTimeEntry
from apps.portal.services.workforce_capacity import enabled, signature
from apps.profitability.workforce_rates import WorkforceRates
from core.time_entries.resource_rates import normalize_band
from core.utils.text import normalize_name


class WorkforceFinancialBands:
    """Preload identities before worker threads; never query within resolve."""

    def __init__(self, rates):
        self.rates = rates
        self.signature = signature()
        self.resolver = WorkforceRates()
        self.names = defaultdict(set)
        self.entries = {}
        self.from_month = getattr(
            settings, "PLANILLA_CAPACITY_FROM_MONTH", "2026-12"
        )
        for uid, people in self.resolver.people.items():
            for person in people:
                self.names[normalize_name(person.name)].add(uid)
        for entry_id, uid, name in ClockifyTimeEntry.objects.filter(
            month__gte=date.fromisoformat(self.from_month + "-01")
        ).values_list("entry_id", "user_id", "user_name"):
            self.entries[entry_id] = uid
            if uid:
                self.names[normalize_name(name)].add(uid)

    def applies(self, day):
        """Earlier approved months retain their original source."""
        return enabled(day.strftime("%Y-%m"))

    def resolve(self, name, day, entry_id="", user_id=""):
        """Band evidence only; do not use the resolver's annual rate table."""
        source = self.resolver.source
        if source is None or not source.rows or source.error:
            return "", "Planilla Máster pendiente", None
        ids = self.names.get(normalize_name(name), set())
        uid = self.entries.get(entry_id) or user_id
        if uid and user_id and uid != user_id:
            return "", "Identidad Clockify en conflicto", None
        uid = uid or (next(iter(ids)) if len(ids) == 1 else "")
        if not uid:
            return "", "Identidad Planilla Máster pendiente", None
        people = self.resolver.people.get(uid, [])
        if len(people) != 1:
            return "", "Identidad Planilla Máster pendiente", None
        periods = [
            p
            for p in people[0].periods.all()
            if p.present and p.start <= day and (p.end is None or day <= p.end)
        ]
        if len(periods) != 1:
            return "", "Vigencia de empleo pendiente", None
        for month in range(day.month, 0, -1):
            moment = (
                day
                if month == day.month
                else date(
                    day.year, month, calendar.monthrange(day.year, month)[1]
                )
            )
            if moment < periods[0].start:
                break
            result = self.resolver.resolve(uid, moment)
            reason = result.get("reason", "")
            if reason not in {
                "",
                "annual_rate_pending",
                "historical_band_pending",
            }:
                return (
                    "",
                    {
                        "employee_link_pending": (
                            "Identidad Planilla Máster pendiente"
                        ),
                        "employment_period_pending": (
                            "Vigencia de empleo pendiente"
                        ),
                        "band_history_conflict": (
                            "Histórico de banda en conflicto"
                        ),
                        "before_2026": "Periodo anterior a Planilla Máster",
                    }.get(reason, "Banda Planilla Máster pendiente"),
                    None,
                )
            band = result.get("band", "")
            rate = self.rates.get(normalize_band(band)) if band else None
            if rate is not None and rate > 0:
                origin = (
                    f"Planilla Máster · {result['source_sheet']}:"
                    f"{result['source_row']} · {result['effective_from']}"
                )
                return band, origin, rate
        return "", "Sin banda vigente historica en Planilla Máster", None

"""Dated HR bands and explicit yearly standard rates for new estimates only."""

import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from django.conf import settings
from django.db import transaction

from apps.datastore.models import SheetSnapshot
from apps.profitability.models import (
    AnnualRateSchedule,
    SourceSnapshot,
    WorkforcePerson,
)
from apps.profitability.workforce import START, header_key, key, source_name
from core.exceptions import DashboardError


@transaction.atomic
def import_rates(year: int) -> AnnualRateSchedule:
    """An explicit exercise prevents January refreshes revaluing prior years."""
    if not 2026 <= year <= 2100:
        raise DashboardError("Las tarifas de Rentabilidad inician en 2026.")
    source = SheetSnapshot.objects.filter(name="Master rates").first()
    if source is None or len(source.rows) < 2:
        raise DashboardError("Falta sincronizar Master rates.")
    headers = [header_key(v) for v in source.rows[0]]
    columns = [i for i, v in enumerate(headers) if v == "costingrate"]
    if not columns:
        raise DashboardError("Master rates no tiene la columna Costing Rate.")
    column = columns[-1]
    rates = {}
    for number, row in enumerate(source.rows[1:], 2):
        if not row or not str(row[0]).strip():
            continue
        band = key(row[0])
        raw = row[column] if len(row) > column else ""
        try:
            rate = Decimal(str(raw).replace("$", "").replace(",", "").strip())
        except InvalidOperation:
            raise DashboardError(
                f"Master rates, fila {number}: tarifa inválida."
            ) from None
        if not rate.is_finite() or rate <= 0 or band.startswith("#"):
            raise DashboardError(
                f"Master rates, fila {number}: falta tarifa positiva."
            )
        if band in rates and Decimal(rates[band]["rate"]) != rate:
            raise DashboardError(
                f"Master rates, fila {number}: "
                "banda duplicada con tarifas distintas."
            )
        rates[band] = {"rate": str(rate), "source_row": number}
    if not rates:
        raise DashboardError("Master rates no tiene tarifas válidas.")
    fingerprint = hashlib.sha256(
        json.dumps(source.rows, sort_keys=True).encode()
    ).hexdigest()
    previous = (
        AnnualRateSchedule.objects.filter(year=year)
        .order_by("-revision")
        .first()
    )
    if previous and previous.fingerprint == fingerprint:
        return previous
    return AnnualRateSchedule.objects.create(
        year=year,
        revision=previous.revision + 1 if previous else 1,
        fingerprint=fingerprint,
        rates=rates,
        source_rows=source.rows,
        source_synced_at=source.synced_at,
    )


class WorkforceRates:
    """Resolve only evidenced bands within one employment spell."""

    def __init__(self, load_people: bool = True):
        """Read an isolated HR revision and local annual schedules once."""
        self.source = (
            SourceSnapshot.objects.filter(
                pk=source_name(settings.PLANILLA_MASTER_SPREADSHEET_ID)
            ).first()
            if settings.PLANILLA_MASTER_SPREADSHEET_ID
            else None
        )
        self.people: dict[str, list[Any]] = {}
        if self.source and load_people:
            people = WorkforcePerson.objects.filter(
                source=self.source, present=True, link_status="matched"
            ).prefetch_related("periods", "changes")
            for person in people:
                self.people.setdefault(person.clockify_user_id, []).append(
                    person
                )
        self.schedules = {}
        for schedule in AnnualRateSchedule.objects.order_by("year", "revision"):
            self.schedules[schedule.year] = schedule

    def metadata(self) -> dict[str, Any]:
        """Source status only, without company-wide employee identities."""
        return {
            "available": bool(self.source and self.source.rows),
            "revision": self.source.revision if self.source else None,
            "synced_at": self.source.synced_at.isoformat()
            if self.source
            else None,
            "error": self.source.error
            if self.source
            else "Planilla Máster pendiente de importar.",
            "calculation_from": START.isoformat(),
            "rate_years": sorted(self.schedules),
            "rate_revisions": {
                str(year): row.revision for year, row in self.schedules.items()
            },
        }

    def resolve(self, user_id: str, day: date) -> dict[str, Any]:
        """Use evidenced bands and a rate from the same exercise only."""
        if day < START:
            return {"reason": "before_2026"}
        candidates = self.people.get(user_id, [])
        if len(candidates) != 1:
            return {"reason": "employee_link_pending"}
        person = candidates[0]
        periods = [
            p
            for p in person.periods.all()
            if p.present and p.start <= day and (p.end is None or day <= p.end)
        ]
        if len(periods) != 1:
            return {"reason": "employment_period_pending", "name": person.name}
        period = periods[0]
        events = [
            c
            for c in person.changes.all()
            if c.present
            and c.status == "effective"
            and c.effective
            and c.effective >= period.start
            and (period.end is None or c.effective <= period.end)
        ]
        evidence = [
            {
                "date": c.effective,
                "band": c.band,
                "sheet": c.source_sheet,
                "row": c.source_row,
            }
            for c in events
            if c.band
        ]
        if (
            period.band
            and period.band_since
            and period.band_since >= period.start
        ):
            evidence.append(
                {
                    "date": period.band_since,
                    "band": period.band,
                    "sheet": period.source_sheet,
                    "row": period.source_row,
                }
            )
        previous = [event for event in evidence if event["date"] <= day]
        if previous:
            last = max(event["date"] for event in previous)
            latest = [event for event in previous if event["date"] == last]
            if len({key(e["band"]) for e in latest}) != 1:
                return {"reason": "band_history_conflict", "name": person.name}
            origin = latest[0]
            # A current assignment that contradicts a later historical change
            # cannot prove the interval after that change.
            if period.current and events and period.band_since:
                last_event = max(c.effective for c in events)
                bands = {
                    key(c.band) for c in events if c.effective == last_event
                }
                if (
                    period.start <= period.band_since <= last_event <= day
                    and bands != {key(period.band)}
                ):
                    return {
                        "reason": "band_history_conflict",
                        "name": person.name,
                    }
        else:
            following = [c for c in events if c.effective > day]
            earliest = min((c.effective for c in following), default=None)
            first = [c for c in following if c.effective == earliest]
            next_anchor = min(
                (e["date"] for e in evidence if e["date"] > day), default=None
            )
            if (
                not first
                or next_anchor != earliest
                or any(
                    c.kind != "movement" or not c.previous_band for c in first
                )
                or len({key(c.previous_band) for c in first}) != 1
            ):
                return {
                    "reason": "historical_band_pending",
                    "name": person.name,
                }
            change = first[0]
            origin = {
                "date": period.start,
                "band": change.previous_band,
                "sheet": change.source_sheet,
                "row": change.source_row,
            }
        result = {
            "name": person.name,
            "band": origin["band"],
            "effective_from": origin["date"].isoformat(),
            "source_sheet": origin["sheet"],
            "source_row": origin["row"],
            "rate_year": day.year,
        }
        schedule = self.schedules.get(day.year)
        rate = schedule.rates.get(key(origin["band"])) if schedule else None
        if not rate:
            return {**result, "reason": "annual_rate_pending"}
        return {
            **result,
            "rate": rate["rate"],
            "rate_revision": schedule.revision,
            "rate_source_row": rate["source_row"],
            "reason": "",
        }

"""Read evidenced personnel by Clockify identity and observation date."""

from datetime import date

from django.utils import timezone

from apps.profitability.workforce import START
from apps.profitability.workforce_rates import WorkforceRates


class WorkforceDirectory:
    """Share HR identity and dated facts without changing report sources."""

    def __init__(self):
        """Reuse the imported identities and existing dated band resolver."""
        self.resolver = WorkforceRates()
        self.source = self.resolver.source
        self.observed = (
            timezone.localtime(self.source.synced_at).date()
            if self.source
            else None
        )

    def person(self, user_id):
        """A duplicated provider identity never selects an arbitrary person."""
        people = self.resolver.people.get(user_id, [])
        return people[0] if len(people) == 1 else None

    def current(self, user_id):
        """Current tab facts are reference data at the HR observation date."""
        person = self.person(user_id)
        if person is None:
            return {"reason": self.identity_reason(user_id)}
        periods = [
            p
            for p in person.periods.all()
            if p.present
            and p.current
            and p.start <= self.observed
            and (p.end is None or self.observed <= p.end)
        ]
        if len(periods) != 1:
            return {"reason": "current_employment_pending"}
        period = periods[0]
        return {
            "reason": "",
            "name": person.name,
            "job": period.job,
            "band": period.band,
            "observed_on": self.observed.isoformat(),
            "source_sheet": period.source_sheet,
            "source_row": period.source_row,
        }

    def identity_reason(self, user_id):
        """Distinguish absent identity from a collision of imported IDs."""
        count = len(self.resolver.people.get(user_id, []))
        return "identity_ambiguous" if count > 1 else "identity_missing"

    def at(self, user_id: str, day: date):
        """Return separate pending reasons for employment, job and band."""
        if day < START:
            return {"reason": "before_2026"}
        person = self.person(user_id)
        if person is None:
            return {"reason": self.identity_reason(user_id)}
        periods = [
            p
            for p in person.periods.all()
            if p.present and p.start <= day and (p.end is None or day <= p.end)
        ]
        if len(periods) != 1:
            return {
                "reason": "employment_period_pending",
                "name": person.name,
                "period_count": len(periods),
            }
        period = periods[0]
        changes = [
            c
            for c in person.changes.all()
            if c.present
            and c.status == "effective"
            and c.effective
            and period.start <= c.effective
            and (period.end is None or c.effective <= period.end)
            and c.kind == "movement"
        ]
        before = [c for c in changes if c.effective <= day]
        following = [c for c in changes if c.effective > day]
        jobs = set()
        if before:
            latest = max(c.effective for c in before)
            jobs = {c.job.strip() for c in before if c.effective == latest}
        elif following:
            first = min(c.effective for c in following)
            jobs = {
                c.previous_job.strip()
                for c in following
                if c.effective == first
            }
        elif period.current and day == self.observed:
            jobs = {period.job.strip()}
        job = next(iter(jobs)) if len(jobs) == 1 and "" not in jobs else ""
        band = self.resolver.resolve(user_id, day)
        band_reason = band.get("reason", "")
        if band_reason == "annual_rate_pending":
            band_reason = ""
        return {
            "reason": "",
            "name": person.name,
            "job": job,
            "job_reason": "" if job else "historical_job_pending",
            "band": band.get("band", "") if not band_reason else "",
            "band_reason": band_reason,
            "band_source_sheet": band.get("source_sheet", ""),
            "band_source_row": band.get("source_row"),
            "source_sheet": period.source_sheet,
            "source_row": period.source_row,
        }

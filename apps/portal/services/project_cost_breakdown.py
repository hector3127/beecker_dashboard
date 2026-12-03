"""Audit rows from the exact entries and rates used in project cost."""

from datetime import date
from typing import Any

from core.utils.text import normalize_name


class CostBreakdown:
    """Accumulate evidence without choosing rates or recalculating totals."""

    def __init__(self) -> None:
        self.rows: dict[tuple[Any, ...], dict[str, Any]] = {}

    def add(
        self,
        entry: Any,
        day: date | None,
        hours: float,
        *,
        band: str = "",
        band_month: str = "",
        rate: float | None = None,
        source: str = "",
        cost: float | None = None,
        missing_reason: str = "",
    ) -> None:
        """Record a previously accepted and priced (or pending) entry."""
        month = day.strftime("%Y-%m") if day else ""
        key = (
            normalize_name(entry.resource_name),
            month,
            band,
            band_month,
            rate,
            source,
            missing_reason,
        )
        row = self.rows.setdefault(
            key,
            {
                "person": entry.resource_name,
                "month": month,
                "band": band,
                "bandMonth": band_month,
                "rate": rate,
                "rateSource": source,
                "hours": 0.0,
                "billableHours": 0.0,
                "nonBillableHours": 0.0,
                "missingHours": 0.0,
                "cost": 0.0 if cost is not None else None,
                "missingReason": missing_reason,
                "entries": [],
            },
        )
        row["hours"] += hours
        row["billableHours" if entry.is_billable else "nonBillableHours"] += (
            hours
        )
        if cost is None:
            row["missingHours"] += hours
        else:
            row["cost"] += cost
        row["entries"].append(
            {
                "id": entry.entry_id,
                "clockifyProjectId": entry.project_id,
                "date": day.isoformat() if day else "",
                "description": entry.description,
                "task": entry.task_name,
                "tags": list(entry.tags),
                "hours": hours,
                "registeredHours": entry.duration_hours,
                "startedAt": entry.started_at.isoformat()
                if entry.started_at
                else "",
                "endedAt": entry.ended_at.isoformat() if entry.ended_at else "",
                "billable": entry.is_billable,
                "cost": cost,
            }
        )

    def result(self) -> dict[str, Any]:
        """Sorted audit rows retain full calculation precision."""
        return {
            "version": 1,
            "rows": sorted(
                self.rows.values(),
                key=lambda row: (
                    normalize_name(row["person"]),
                    row["month"],
                    row["rate"] or 0,
                    row["missingReason"],
                ),
            ),
        }

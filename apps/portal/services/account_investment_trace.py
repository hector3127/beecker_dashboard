"""Group investment evidence without recalculating financial costs."""

from typing import Any

from apps.portal.services.investment_accounts import is_investment

TAGS = {
    "INV_COMERCIAL": "commercial",
    "INV_PRODUCTO": "product",
    "INV_OPERATIVA": "investment",
}


def entry_bucket(pid: str, detail: dict[str, Any]) -> str:
    """Use explicit tags; ambiguous or untagged zero IDs remain unclassified."""
    tags = {str(tag).strip().upper() for tag in detail.get("tags", [])}
    kinds = {TAGS[tag] for tag in tags if tag in TAGS}
    return (
        next(iter(kinds))
        if len(kinds) == 1
        else "unclassified"
        if kinds or is_investment(pid)
        else "operational"
    )


class InvestmentTrace:
    """Group amounts and original hours by month, person and rate."""

    def __init__(self) -> None:
        self.groups: dict[tuple[Any, ...], dict[str, Any]] = {}
        self.seen: set[str] = set()

    def add(
        self,
        pid: str,
        month: str,
        bucket: str,
        entry_id: str,
        amount: float | None,
        detail: dict[str, Any],
    ) -> None:
        """Include entries once, preserving unknown hours and costs."""
        if entry_id in self.seen:
            return
        self.seen.add(entry_id)
        tags = tuple(
            sorted({str(t).strip().upper() for t in detail.get("tags", [])})
        )
        key = (
            pid,
            month,
            bucket,
            detail.get("person"),
            detail.get("band"),
            detail.get("rate"),
            detail.get("rate_source"),
            detail.get("band_month"),
            tags,
        )
        group = self.groups.setdefault(
            key,
            {
                "project": pid,
                "month": month,
                "bucket": bucket,
                "person": detail.get("person") or "Persona pendiente",
                "band": detail.get("band"),
                "rate": detail.get("rate"),
                "rate_source": detail.get("rate_source")
                or "Fuente de tarifa pendiente",
                "band_month": detail.get("band_month"),
                "tags": list(tags),
                "hours": None,
                "amount": None,
                "partial": False,
                "entry_ids": [],
            },
        )
        group["entry_ids"].append(entry_id)
        hours = detail.get("hours")
        if isinstance(hours, int | float):
            group["hours"] = (group["hours"] or 0) + hours
        else:
            group["partial"] = True
        if amount is not None:
            group["amount"] = (group["amount"] or 0) + amount
        else:
            group["partial"] = True
        if bucket == "unclassified":
            group["partial"] = True

    def rows(self) -> list[dict[str, Any]]:
        """Keep four decimals so the groups add up to the monthly cost."""
        return [
            {
                **group,
                "hours": round(group["hours"], 2)
                if group["hours"] is not None
                else None,
                "amount": round(group["amount"], 4)
                if group["amount"] is not None
                else None,
            }
            for group in self.groups.values()
        ]

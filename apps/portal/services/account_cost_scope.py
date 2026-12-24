"""Separate zero-project investment from payroll without preparing costs."""

from typing import Any

KINDS = ("commercial", "product", "investment", "unclassified")


def cost_scope(
    payroll: list[dict[str, Any]], zero: list[dict[str, Any]]
) -> dict[str, Any]:
    """Sum available evidence; an absent scope remains unknown, not zero."""

    def total(rows: list[dict[str, Any]], key: str) -> float | None:
        values = [row[key] for row in rows if row.get(key) is not None]
        return round(sum(values), 2) if values else None

    def pending(rows: list[dict[str, Any]]) -> list[str]:
        return sorted(
            {
                f"{row['scope_project']}: {text}"
                if row.get("scope_project")
                else text
                for row in rows
                for text in row.get("pending", [])
            }
        )

    return {
        "payroll": total(payroll, "cost"),
        "zero_cost": total(zero, "cost"),
        **{f"zero_{kind}": total(zero, kind) for kind in KINDS},
        "payroll_partial": not payroll
        or any(
            row.get("partial") or row.get("cost") is None for row in payroll
        ),
        "zero_partial": not zero
        or any(row.get("partial") or row.get("cost") is None for row in zero),
        "payroll_pending": pending(payroll),
        "zero_pending": [
            "Inversión .000 pendiente: no hay vínculos confirmados "
            "para esta cuenta."
        ]
        if not zero
        else pending(zero),
    }

"""Reuse detail costs and the account revenue already loaded by the table."""

from typing import Any

from django.core.cache import cache

from apps.portal.services import financial_results
from apps.portal.services.revenue_costs import account_project_cost, key
from core.utils.text import normalize_name


def metadata_key(account: Any) -> Any:
    """Llave del corte de ingresos por cuenta, periodo y version de costos."""
    return "portal:cost-audit:revenue:v6:" + key(
        "audit:" + normalize_name(account or "")
    )


def remember(result: Any, account: Any = None) -> Any:
    """Guarda el ingreso de los proyectos validados por la auditoria."""
    if financial_results.enabled():
        return
    rows = result.get("projects", [result])
    values = cache.get(metadata_key(account)) or {}
    for row in rows:
        values[row["id"].casefold()] = row.get("revenue", 0)
    cache.set(metadata_key(account), values, 86400)


def prepared_detail(pid: Any, account: Any = None) -> Any:
    # Account membership was verified by the table query; never reuse
    # another account's metadata.
    """Detalle de costos ya preparado, solo dentro de la cuenta verificada."""
    if financial_results.enabled():
        return None
    values = cache.get(metadata_key(account))
    if not isinstance(values, dict) or pid.casefold() not in values:
        return None
    cost = account_project_cost(pid, account)
    if (
        not cost
        or cost.get("financial_grouping_version") != 3
        or "sprints" not in cost
        or any("people" not in g for g in cost["sprints"])
    ):
        return None
    result = {
        k: v
        for k, v in cost.items()
        if k not in {"entries", "entry_months", "entry_details"}
    }
    revenue = values[pid.casefold()]
    revenue = 0 if revenue is None else revenue
    result.update(
        {
            "revenue": revenue,
            "no_revenue": revenue == 0,
            "gross_profit": round(revenue - cost["cost"], 2),
            "margin": round((revenue - cost["cost"]) / revenue * 100, 2)
            if revenue > 0
            else None,
            "margin_provisional": not cost["complete"],
        }
    )
    return result


def summary_key(account: Any = None) -> Any:
    """Llave del resumen de auditoria de una cuenta y periodo."""
    return metadata_key(account) + ":summary"


def prepared_summary(account: Any = None) -> Any:
    """Resumen de auditoria preparado, sin leer las fuentes."""
    if financial_results.enabled():
        saved = financial_results.read_audit(account)
        if saved is not None:
            return saved
        from apps.portal.services.financial_sources import financial_reader
        from apps.portal.services.project_profitability import (
            add_project_revenue,
        )
        from apps.portal.services.revenue_costs import (
            cost_summary,
            prepared_cost_scope,
        )

        with prepared_cost_scope():
            return _coherent_summary(
                add_project_revenue(
                    cost_summary(account=account), financial_reader(), account
                ),
                account,
            )
    saved = cache.get(summary_key(account))
    if not saved:
        return None
    return _coherent_summary(saved, account)


def _coherent_summary(saved: Any, account: Any) -> Any:
    """Rows, counters and total always come from the same deduplicated cut."""
    result = dict(saved)
    cuts = dict(saved.get("_project_cuts", {}))
    rows, entries, details = [], {}, {}
    pending = future = consulted = 0
    complete = True
    for original in saved.get("projects", []):
        row = dict(original)
        if row.get("future"):
            future += 1
            rows.append(row)
            continue
        cost = account_project_cost(row["id"], account) or cuts.get(
            row["id"].casefold()
        )
        if cost:
            cuts[row["id"].casefold()] = cost
            consulted += 1
            entries.update(cost.get("entries", {}))
            complete = complete and bool(cost.get("complete"))
            row.update(
                {
                    "cost": cost.get("cost"),
                    "hours": cost.get("hours"),
                    "complete": bool(cost.get("complete")),
                    "error": None,
                    "missing_hours": cost.get("missing_hours", 0),
                }
            )
            revenue = row.get("revenue")
            if revenue is not None and cost.get("cost") is not None:
                row["gross_profit"] = round(revenue - cost["cost"], 2)
                row["margin"] = (
                    round(row["gross_profit"] / revenue * 100, 2)
                    if revenue > 0
                    else None
                )
                row["margin_provisional"] = not cost.get("complete")
            detail = {
                k: v
                for k, v in cost.items()
                if k not in {"entries", "entry_months", "entry_details"}
            }
            detail.update(
                {
                    k: row[k]
                    for k in [
                        "revenue",
                        "gross_profit",
                        "margin",
                        "margin_provisional",
                    ]
                    if k in row
                }
            )
            details[row["id"].casefold()] = detail
        else:
            pending += 1
            complete = False
            row.update(
                {
                    "cost": None,
                    "hours": None,
                    "complete": False,
                    "gross_profit": None,
                    "margin": None,
                }
            )
        rows.append(row)
    result.update(
        {
            "projects": rows,
            "prepared_details": details,
            "pending": pending,
            "future": future,
            "consulted": consulted,
            "cost": round(sum(entries.values()), 2),
            "deduplicated_entries": len(entries),
            "complete": complete and not pending,
        }
    )
    if not financial_results.enabled():
        cache.set(
            summary_key(account), {**result, "_project_cuts": cuts}, 86400
        )
    result.pop("_project_cuts", None)
    return result


def remember_summary(result: Any, account: Any = None) -> Any:
    """Guarda el resumen de auditoria con sus detalles disponibles."""
    if financial_results.enabled():
        return result
    remember(result, account)
    return _coherent_summary(result, account)

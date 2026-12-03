"""Sold versus actual margin, joined by DataRevenue opportunity (column C)."""

from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any

from django.utils import timezone

from apps.portal.services.executive_period import bounds, contains
from apps.portal.services.financial_identity import cost_identity
from apps.portal.services.financial_service_classification import (
    operational_service,
    travel_reimbursement,
)
from apps.portal.services.financial_sources import (
    financial_reader as build_sheet_repository,
)
from apps.portal.services.revenue import INVOICE_STATUSES, REVENUE_STATUSES
from apps.portal.services.revenue_costs import (
    cached_project_cost,
    project_cost_error,
)
from core.utils.dates import to_datetime
from core.utils.text import normalize_name

OPPORTUNITY_VERSION = 14
# Revenue operado usa la fecha G como fecha del servicio mientras Finanzas no
# confirme que lo es; el valor viaja en el contrato para poder mostrarlo.
OPERATED_STATUS = "assumed_service_date_g"


def number(value: Any) -> Any:
    """Convierte una celda a numero; None si no es valida."""
    try:
        result = Decimal(str(value).replace(",", "").replace("$", "").strip())
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def sold_percent(value: Any, *, fractional: bool = False) -> Any:
    """Convierte la fraccion de Sheets a puntos porcentuales."""
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    result = number(text.replace("%", ""))
    if result is None:
        return None
    if fractional and isinstance(value, (int, float, Decimal)):
        return float(result * 100)
    return float(result if "%" in text or abs(result) > 1 else result * 100)


def excluded_service(
    value: Any, project: Any = "", opportunity: Any = ""
) -> Any:
    """Indica si el servicio queda fuera del margen por oportunidad."""
    name = normalize_name(operational_service(value, project, opportunity))
    return travel_reimbursement(project) or any(
        token in name
        for token in ("licens", "licenc", "saas", "specialized", "especializ")
    )


def build_opportunities(
    reader: Any = None, *, include_entries: bool = False
) -> Any:
    """Arma el margen vendido y real de cada oportunidad."""
    reader = reader or build_sheet_repository()
    source = reader.read_values("DataRevenue")
    # Bookings usa el mismo rango G/H seleccionado en Business Overview.
    # No incluir mensualidades de otros periodos de la oportunidad.
    bookings: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
    for row in source[1:]:
        if (
            len(row) < 8
            or str(row[0]).strip().casefold() not in REVENUE_STATUSES
            or excluded_service(row[3], row[4], row[2])
            or not contains(to_datetime(row[6]))
            or any(
                str(cell).strip().casefold()
                in {"total", "subtotal", "grand total", "total general"}
                for cell in row[:7]
            )
        ):
            continue
        amount = number(row[7])
        name = str(row[2] or "").strip()
        if amount is not None and name:
            bookings[
                (normalize_name(str(row[1] or "")), normalize_name(name))
            ] += amount
    from apps.portal.services.opportunity_cost_scope import (
        month_owners,
        opportunity_scope,
    )

    ownership = month_owners(source)
    today = timezone.localdate()
    groups: dict[Any, Any] = {}
    # Ownership is checked against the entire source: a shared project must not
    # silently allocate its full cost to multiple commercial opportunities.
    owners = defaultdict(set)
    period_owners = defaultdict(set)
    for row in source[1:]:
        if (
            len(row) < 8
            or str(row[0]).strip().casefold() not in REVENUE_STATUSES
        ):
            continue
        account, opportunity, pid = (
            str(row[i] or "").strip() for i in (1, 2, 4)
        )
        moment = to_datetime(row[6])
        amount = number(row[7])
        if (
            opportunity
            and pid
            and amount
            and contains(moment)
            and not excluded_service(row[3], row[4], row[2])
        ):
            owner = (normalize_name(account), normalize_name(opportunity))
            period_owners[cost_identity(pid)].add(owner)
            if moment and moment.date() <= timezone.localdate():
                owners[cost_identity(pid)].add(owner)
    for pid, candidates in period_owners.items():
        if not owners[pid]:
            owners[pid] = candidates
    for row in source[1:]:
        if (
            len(row) < 8
            or str(row[0]).strip().casefold() not in REVENUE_STATUSES
        ):
            continue
        moment = to_datetime(row[6])
        if (
            moment is None
            or excluded_service(row[3], row[4], row[2])
            or not contains(moment)
        ):
            continue
        if any(
            str(c).strip().casefold()
            in {"total", "subtotal", "grand total", "total general"}
            for c in row[:7]
        ):
            continue
        amount = number(row[7])
        if amount is None:
            continue
        account, name, pid = (str(row[i] or "").strip() for i in (1, 2, 4))
        identity: tuple[Any, ...] = (
            normalize_name(account),
            normalize_name(name),
        )
        # Rows without an opportunity remain visible for correction, never
        # merged.
        if not name:
            identity = (*identity, len(groups))
        item = groups.setdefault(
            identity,
            {
                "account": account,
                "name": name or "Sin oportunidad",
                "ids": set(),
                "services": set(),
                "revenue": Decimal(0),
                "operated_revenue": Decimal(0),
                "invoiced": Decimal(0),
                "confirmed": Decimal(0),
                "collected": Decimal(0),
                "margins": set(),
                "missing_margin": 0,
                "project_revenue": defaultdict(Decimal),
                "issues": [],
                "projects": [],
            },
        )
        item["revenue"] += amount
        if moment.date() <= today:
            item["operated_revenue"] += amount
        state = str(row[0]).strip().casefold()
        if state in INVOICE_STATUSES:
            item["invoiced"] += amount
        else:
            item["confirmed"] += amount
        if state in {"collected", "collected factoring"}:
            item["collected"] += amount
        if pid:
            item["ids"].add(pid)
            item["project_revenue"][pid] += amount
        else:
            item["issues"].append("Fila sin Project ID")
        item["services"].add(operational_service(row[3], row[4], row[2]))
        # DataRevenue se lee con UNFORMATTED_VALUE: 1.265 equivale a
        # 126.5%, igual que 0.6 equivale a 60%; no inferir por magnitud.
        margin = sold_percent(row[8] if len(row) > 8 else None, fractional=True)
        if margin is None:
            item["missing_margin"] += 1
        else:
            item["margins"].add(margin)
    result = []
    account_costs: dict[str, Any] = {}
    for identity, item in groups.items():
        account_cost = account_costs.setdefault(
            item["account"],
            {"entries": {}, "available": False, "partial": False},
        )
        if not item["ids"] or item["issues"]:
            account_cost["partial"] = True
        entries = {}
        partial = False
        for pid in sorted(item["ids"], key=str.casefold):
            project_issues = []
            shared = len(owners[cost_identity(pid)]) > 1 or bool(
                owners[cost_identity(pid)]
                and identity not in owners[cost_identity(pid)]
            )
            from apps.portal.services.roc_allocation import (
                account_scope,
                country,
            )

            saved = account_scope(
                cached_project_cost(pid), pid, item["account"], reader
            )
            if saved and saved.get("roc_market"):
                candidates = {
                    owner
                    for owner in owners[cost_identity(pid)]
                    if country(owner[0]) == saved["roc_market"]
                }
                shared = len(candidates) > 1
            account_saved = saved
            saved, allocation = opportunity_scope(
                saved, pid, item["account"], item["name"], ownership
            )
            shared = bool(allocation["overlap_months"])
            if shared:
                project_issues.append(
                    "ID compartido: meses superpuestos en DataRevenue G: "
                    + ", ".join(allocation["overlap_months"])
                    + ". Horas pendientes de asignación; no se repiten."
                )
            if not saved:
                project_issues.append(
                    "Costo pendiente: "
                    + str(project_cost_error(pid) or "sin corte disponible")
                )
            elif not saved.get("complete"):
                project_issues.append(
                    "Costo parcial: faltan bandas, tarifas o registros"
                )
            if saved and saved.get("allocation_pending_entries"):
                project_issues.append(saved["allocation_note"])
            if saved:
                entries.update(saved.get("entries", {}))
                account_cost["entries"].update(account_saved.get("entries", {}))
                account_cost["available"] |= bool(
                    account_saved.get("entries")
                    or account_saved.get("complete")
                )
            # Un ID compartido dentro de la cuenta cuenta una sola vez.
            # Si abarca varias cuentas sigue siendo una referencia parcial.
            account_cost["partial"] |= not bool(
                account_saved and account_saved.get("complete")
            ) or (
                len({owner[0] for owner in owners[cost_identity(pid)]}) > 1
                and not saved.get("roc_market")
            )
            partial = partial or bool(project_issues)
            project_revenue = float(item["project_revenue"][pid])
            allocation_pending = (
                bool(saved and saved.get("allocation_pending")) or shared
            )
            project_cost = saved.get("cost") if saved else None
            project_profit = (
                round(project_revenue - project_cost, 2)
                if project_cost is not None and not allocation_pending
                else None
            )
            project_margin = (
                round(project_profit / project_revenue * 100, 2)
                if project_profit is not None and project_revenue
                else None
            )
            item["projects"].append(
                {
                    "id": pid,
                    "hours": saved.get("hours") if saved else None,
                    "revenue": round(project_revenue, 2),
                    "gross_profit": project_profit,
                    "margin": project_margin,
                    "partial": bool(project_issues),
                    "shared": shared,
                    "allocation_pending": allocation_pending,
                    "scope_months": allocation["exclusive_months"]
                    if allocation["applied"]
                    else [],
                    "overlap_months": allocation["overlap_months"],
                    "cost": project_cost,
                    "issues": project_issues,
                    "included_ids": saved.get("included_ids", [])
                    if saved
                    else [],
                }
            )
        item["issues"] = sorted(set(item["issues"]))
        partial = partial or bool(item["issues"])
        if item["missing_margin"]:
            item["issues"].append("Margen vendido faltante en columna I")
        conflict = len(item["margins"]) > 1
        if conflict:
            item["issues"].append(
                "Columna I contiene márgenes distintos para la misma "
                "oportunidad; validar fuente"
            )
        sold = (
            next(iter(item["margins"]))
            if len(item["margins"]) == 1 and not item["missing_margin"]
            else None
        )
        cost = (
            round(sum(entries.values()), 2)
            if entries
            or all(not p["issues"] for p in item["projects"])
            and item["projects"]
            else None
        )
        revenue = float(item["revenue"])
        actual = (
            round((revenue - cost) / revenue * 100, 2)
            if revenue
            and cost is not None
            and not any(
                p.get("allocation_pending", p["shared"])
                for p in item["projects"]
            )
            else None
        )
        result.append(
            {
                "account": item["account"],
                "name": item["name"],
                "revenue": round(revenue, 2),
                # Sin oportunidad no hay a que sumar: Pendiente, no cero.
                "bookings": round(float(booked), 2)
                if (booked := bookings.get(identity)) is not None
                else None,
                "operated_revenue": round(float(item["operated_revenue"]), 2),
                "operated_revenue_status": OPERATED_STATUS,
                "invoiced": round(float(item["invoiced"]), 2),
                "confirmed": round(float(item["confirmed"]), 2),
                "collected": round(float(item["collected"]), 2),
                "cost": cost,
                "allocation_pending": any(
                    p.get("allocation_pending", p.get("shared"))
                    for p in item["projects"]
                ),
                "available_project_cost": round(sum(entries.values()), 2),
                "sold_margin": sold,
                "actual_margin": actual,
                "deviation_pp": round(actual - sold, 2)
                if actual is not None and sold is not None
                else None,
                "partial": partial,
                "projects": item["projects"],
                "issues": item["issues"],
                "services": sorted(item["services"]),
                "ids": sorted(item["ids"]),
            }
        )
    from django.conf import settings

    from apps.portal.services.cost_project_inventory import inventory
    from apps.portal.services.investment_accounts import is_investment

    has_inventory = settings.CLOCKIFY_STORE_ENABLED or any(
        reader.sheet_exists(name)
        for name in ("MPB", "Proyectos", "Historico_Proyectos", "ROC")
    )
    extra_projects = inventory(reader).values() if has_inventory else []
    declared_services: dict[str, set[str]] = defaultdict(set)
    for row in source[1:]:
        if len(row) >= 8 and contains(to_datetime(row[6])):
            declared_services[cost_identity(str(row[4] or ""))].add(str(row[3]))
    revenue_project_ids = {
        cost_identity(str(row[4] or "")) for row in source[1:] if len(row) > 4
    }
    for project in extra_projects:
        services = declared_services.get(
            cost_identity(project["id"])
        ) or project.get("services", set())
        if all(
            excluded_service(service, project["id"])
            for service in services or {""}
        ):
            continue
        saved = cached_project_cost(project["id"])
        for name in project["accounts"]:
            if not is_investment(project["id"]) and any(
                normalize_name(r["account"]) == normalize_name(name)
                and project["id"].casefold()
                in {pid.casefold() for pid in r["ids"]}
                for r in result
            ):
                continue
            target = next(
                (
                    state
                    for account, state in account_costs.items()
                    if normalize_name(account) == normalize_name(name)
                ),
                None,
            )
            if target is not None:
                if (
                    saved
                    and saved.get("cost", 0)
                    and not is_investment(project["id"])
                    and cost_identity(project["id"]) not in revenue_project_ids
                ):
                    target.setdefault("revenue_unlinked_projects", set()).add(
                        project["id"]
                    )
                if is_investment(project["id"]):
                    target.setdefault("investment_entries", {}).update(
                        saved.get("entries", {}) if saved else {}
                    )
                if saved and not project["id"].upper().startswith("ROC."):
                    target["entries"].update(saved.get("entries", {}))
                    target["available"] = True
                if not saved or not saved.get("complete"):
                    target["partial"] = True
    return {
        "accounts": account_totals(
            result, account_costs, include_entries=include_entries
        ),
        "opportunities": sorted(
            result,
            key=lambda r: (r["account"].casefold(), r["name"].casefold()),
        ),
        "start": bounds()[0].isoformat(),
        "end": bounds()[1].isoformat(),
        "version": OPPORTUNITY_VERSION,
        "excluded": (
            "Licencias, SaaS, servicios especializados sin excepción operativa "
            "y viáticos"
        ),
    }


def account_totals(
    rows: list[Any], costs: dict[str, Any], *, include_entries: bool = False
) -> list[Any]:
    """Totales por cuenta; costo deduplicado y margen vendido ponderado."""
    groups: dict[str, list[Any]] = defaultdict(list)
    for row in rows:
        groups[row["account"]].append(row)
    result = []
    for account, items in groups.items():

        def total(field: str, source: list[Any] = items) -> float | None:
            values = [
                Decimal(str(r[field])) for r in source if r[field] is not None
            ]
            return round(float(sum(values)), 2) if values else None

        revenue = total("revenue")
        state = costs[account]
        cost = (
            round(sum(state["entries"].values()), 2)
            if state["available"]
            else None
        )
        known = [r for r in items if r["sold_margin"] is not None]
        weight = sum(Decimal(str(r["revenue"])) for r in known)
        sold = (
            round(
                float(
                    sum(
                        Decimal(str(r["revenue"]))
                        * Decimal(str(r["sold_margin"]))
                        for r in known
                    )
                    / weight
                ),
                2,
            )
            if weight
            else None
        )
        actual = (
            round((revenue - cost) / revenue * 100, 2)
            if revenue and cost is not None
            else None
        )
        sold_partial = len(known) != len(items)
        result.append(
            {
                "account": account,
                "count": len(items),
                "bookings": total("bookings"),
                "bookings_partial": any(r["bookings"] is None for r in items),
                "period_revenue": revenue,
                "operated_revenue": total("operated_revenue"),
                "invoiced": total("invoiced"),
                "collected": total("collected"),
                "cost": cost,
                "cost_partial": state["partial"],
                "revenue_partial": bool(state.get("revenue_unlinked_projects")),
                "revenue_unlinked_projects": sorted(
                    state.get("revenue_unlinked_projects", ())
                ),
                "investment_cost": round(
                    sum(state.get("investment_entries", {}).values()), 2
                ),
                "cost_without_investment": round(
                    cost - sum(state.get("investment_entries", {}).values()), 2
                )
                if cost is not None
                else None,
                "margin_without_investment": round(
                    (
                        revenue
                        - cost
                        + sum(state.get("investment_entries", {}).values())
                    )
                    / revenue
                    * 100,
                    2,
                )
                if revenue and cost is not None
                else None,
                "sold_margin": sold,
                "sold_partial": sold_partial,
                "actual_margin": actual,
                "deviation_pp": round(actual - sold, 2)
                if actual is not None and sold is not None
                else None,
                "partial": bool(
                    state["partial"]
                    or sold_partial
                    or state.get("revenue_unlinked_projects")
                ),
                "sold_source_warning": any(
                    r["sold_margin"] is not None and r["sold_margin"] > 100
                    for r in items
                ),
            }
        )
    if include_entries:
        # Internal report consolidation only; default API payload is unchanged.
        for row in result:
            state = costs[row["account"]]
            row["_entries"] = (
                dict(state["entries"]) if state["available"] else None
            )
            row["_ids"] = sorted(
                {
                    pid
                    for item in groups[row["account"]]
                    for pid in item.get("ids", [])
                }
            )
    return sorted(result, key=lambda r: r["account"].casefold())


def opportunity_summary(rows: Any) -> Any:
    """Arithmetic means of known margins; compare deviation on matched pairs."""
    total = len(rows)
    complete = sum(not r["partial"] and r["cost"] is not None for r in rows)
    sold = [r["sold_margin"] for r in rows if r["sold_margin"] is not None]
    actual = [
        r["actual_margin"]
        for r in rows
        if r["actual_margin"] is not None and not r.get("allocation_pending")
    ]
    deviations = [
        r["deviation_pp"]
        for r in rows
        if r["deviation_pp"] is not None and not r.get("allocation_pending")
    ]

    def mean(values: list[float]) -> float | None:
        return round(sum(values) / len(values), 2) if values else None

    return {
        "total": total,
        "complete": complete,
        "pending": total - complete,
        "complete_pct": round(complete / total * 100, 1) if total else 0,
        "pending_pct": round((total - complete) / total * 100, 1)
        if total
        else 0,
        "sold": mean(sold),
        "sold_count": len(sold),
        "actual": mean(actual),
        "actual_count": len(actual),
        "deviation": mean(deviations),
        "deviation_count": len(deviations),
    }

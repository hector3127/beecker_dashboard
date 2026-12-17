"""Base Clockify ROC persistida, sin alterar los cálculos existentes."""

import calendar
import re
from datetime import date
from zoneinfo import ZoneInfo

from django.db import transaction

from apps.clockify.constants import REPORT_TIMEZONE
from apps.clockify.services.clockify_client import ClockifyClient
from apps.datastore.models import ClockifyTimeEntry, SheetSnapshot
from apps.datastore.services.clockify_sync import (
    build_entry,
    build_month_payload,
)
from apps.portal.models import RocClockifyEntry, RocClockifyImport

# Inclusión confirmada por Héctor el 20/11/2026. El grupo remoto no lo devuelve.
ROC_ADDITIONAL_USER_IDS = ("61d6133aa445be6d7176f601",)


def include_confirmed_people(rows, start, end):
    """Añade registros locales confirmados, una sola vez por ID Clockify."""
    for entry in ClockifyTimeEntry.objects.filter(
        user_id__in=ROC_ADDITIONAL_USER_IDS,
        entry_date__range=(start, end),
    ).iterator():
        rows.setdefault(
            entry.entry_id,
            (
                {
                    "source": "ClockifyTimeEntry",
                    "scope": "ROC: inclusión confirmada por Héctor 20/11/2026",
                    "type": "",
                },
                entry,
            ),
        )
    return rows


def service_map():
    """Clasifica por ROC ID sin duplicar horas por cada bot."""
    sheet = SheetSnapshot.objects.filter(name="Servicios").first()
    if not sheet or not sheet.rows:
        raise ValueError("Falta sincronizar la hoja Servicios.")
    columns = {
        str(v).strip().casefold(): i for i, v in enumerate(sheet.rows[0])
    }
    mapping = {}
    for row in sheet.rows[1:]:
        if len(row) <= max(columns["roc id"], columns["service"]):
            continue
        project = str(row[columns["roc id"]]).strip().upper()
        service = str(row[columns["service"]]).strip().upper()
        if project and service:
            mapping.setdefault(project, set()).add(service)
    return {
        key: next(iter(values)) if len(values) == 1 else ""
        for key, values in mapping.items()
    }


def classify(project, mapping):
    """Coincidencia única del código; no infiere servicio por prefijo."""
    matches = {
        value
        for key, value in mapping.items()
        if re.search(
            r"(?<![\w.])" + re.escape(key) + r"(?![\w.])", project.upper()
        )
    }
    return next(iter(matches)) if len(matches) == 1 else ""


def find_group(client, workspace, month):
    """Resuelve ROC mediante el reporte agrupado de Clockify."""
    payload = build_month_payload(month, 1)
    payload["summaryFilter"] = {"groups": ["USER_GROUP"], "sortColumn": "GROUP"}
    response = client._send(
        "POST",
        f"https://reports.api.clockify.me/v1/workspaces/{workspace}/reports/summary",
        json=payload,
    )
    response.raise_for_status()
    groups = response.json().get("groupOne", [])
    ids = {
        row["_id"][0]
        for row in groups
        if row.get("name", "").strip().upper() == "ROC"
        and isinstance(row.get("_id"), list)
        and len(row["_id"]) == 1
    }
    if len(ids) != 1:
        raise ValueError(
            "No se pudo identificar un grupo ROC único en Clockify."
        )
    return ids.pop()


class UnstableReportError(ValueError):
    """Clockify count changed or disagreed during a paginated read."""


def download_month(client, workspace, group, month, last):
    """One isolated attempt; rejected rows never leak into another attempt."""
    entries = {}
    signatures = set()
    count = 0
    expected = None
    for page in range(1, 201):
        payload = build_month_payload(month, page)
        payload["dateRangeEnd"] = f"{last.isoformat()}T23:59:59.999"
        payload["userGroups"] = {
            "ids": [group],
            "contains": "CONTAINS",
            "status": "ALL",
        }
        response = client.post_workspace_report(workspace, payload)
        response.raise_for_status()
        body = response.json()
        rows = body.get("timeentries")
        if not isinstance(rows, list):
            raise ValueError("Reporte incompleto: falta timeentries.")
        if body.get("totals"):
            announced = body["totals"][0].get("entriesCount")
            if page == 1:
                expected = announced
            elif (
                announced is not None
                and expected is not None
                and announced != expected
            ):
                raise UnstableReportError(
                    f"Reporte cambió en {month:%Y-%m}: {expected}/{announced}."
                )
        signature = tuple(row.get("_id") or row.get("id") for row in rows)
        if rows and signature in signatures:
            raise ValueError("Página repetida; se conserva el corte anterior.")
        signatures.add(signature)
        for row in rows:
            key = row.get("_id") or row.get("id")
            if not key or key in entries:
                raise ValueError("ID ausente o duplicado en Clockify.")
            entry = build_entry(row, month, ZoneInfo(REPORT_TIMEZONE))
            if not entry.entry_date or not month <= entry.entry_date <= last:
                raise ValueError("Registro fuera del rango solicitado.")
            entries[key] = (row, entry)
        count += len(rows)
        if len(rows) < payload["detailedFilter"]["pageSize"]:
            break
    else:
        raise ValueError("Reporte excede el límite de páginas.")
    if expected is not None and count != expected:
        raise UnstableReportError(
            f"Reporte incompleto en {month:%Y-%m}: {count}/{expected}."
        )
    return entries


def download(client, workspace, group, start, end, progress):
    """Publish only verified months, retrying an inconsistent month in full."""
    entries = {}
    month = start
    while month <= end:
        last = min(
            end,
            month.replace(day=calendar.monthrange(month.year, month.month)[1]),
        )
        for attempt in range(1, 4):
            try:
                monthly = download_month(client, workspace, group, month, last)
                break
            except UnstableReportError as error:
                if attempt == 3:
                    raise ValueError(
                        f"{error} No se publicó el corte ROC tras 3 intentos; "
                        "se conserva la importación anterior."
                    ) from error
                progress(
                    f"ROC {month:%Y-%m}: conteo inconsistente ({error}); "
                    f"reintentando sólo este mes ({attempt + 1}/3)."
                )
        if entries.keys() & monthly.keys():
            raise ValueError("ID duplicado entre meses de Clockify.")
        entries.update(monthly)
        progress(f"{month:%Y-%m}: {len(monthly)} registros")
        month = date(month.year + (month.month == 12), month.month % 12 + 1, 1)
    return entries


def sync_roc(api_key, workspace, end, progress=print, *, incremental=False):
    """Reemplazo atómico e idempotente de la base ROC de 2026."""
    if end.year != 2026:
        raise ValueError("Esta importación está limitada al año 2026.")
    start = date(2026, 1, 1)
    mapping = service_map()
    client = ClockifyClient(api_key)
    group = find_group(client, workspace, end.replace(day=1))
    from apps.portal.services import roc_incremental
    from core.data_cache import read_revision

    inputs = read_revision()
    staged = []
    if incremental:
        rows, staged = roc_incremental.download(
            client, workspace, group, end, progress
        )
    else:
        rows = download(client, workspace, group, start, end, progress)
    if not rows:
        raise ValueError("Reporte ROC vacío; no se reemplazó la base.")
    rows = include_confirmed_people(rows, start, end)
    if read_revision() != inputs:
        raise ValueError(
            "Las fuentes locales cambiaron durante ROC; vuelve a sincronizar."
        )
    with transaction.atomic():
        run = RocClockifyImport.objects.create(
            workspace_id=workspace,
            group_id=group,
            start_date=start,
            end_date=end,
            entry_count=len(rows),
            total_seconds=sum(
                entry.duration_seconds for _, entry in rows.values()
            ),
            classification_snapshot=mapping,
        )
        RocClockifyEntry.objects.all().delete()
        RocClockifyEntry.objects.bulk_create(
            [
                RocClockifyEntry(
                    import_run=run,
                    entry_id=entry.entry_id,
                    project_id=entry.project_id,
                    project=entry.project_name,
                    client=str(raw.get("clientName") or ""),
                    description=entry.description,
                    task=entry.task_name,
                    user_id=entry.user_id,
                    user=entry.user_name,
                    tags=entry.tags,
                    entry_type=str(raw.get("type") or ""),
                    billable=entry.billable,
                    entry_date=entry.entry_date,
                    month=entry.month,
                    duration_seconds=entry.duration_seconds,
                    service=classify(entry.project_name, mapping),
                    raw={
                        key: value
                        for key, value in raw.items()
                        if key
                        not in {"userCustomFields", "customFields", "userEmail"}
                    },
                )
                for raw, entry in rows.values()
            ],
            batch_size=250,
        )
        from apps.portal.services.roc_prepared_hours import prepare_months

        prepare_months()
        if incremental:
            roc_incremental.publish(staged)
        else:
            from apps.portal.models import RocClockifyMonth

            RocClockifyMonth.objects.filter(
                workspace_id=workspace, group_id=group
            ).delete()
    return run

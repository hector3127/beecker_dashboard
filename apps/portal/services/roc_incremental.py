"""Recheck ROC history and download changed or open monthly detail."""

import calendar
import hashlib
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.clockify.constants import REPORT_TIMEZONE
from apps.clockify.exceptions import ClockifyRequestError
from apps.datastore.models import ClockifyMonthSync
from apps.datastore.services.change_detection import (
    months_open_by_lock,
    read_lock,
)
from apps.datastore.services.clockify_sync import (
    build_entry,
    build_month_payload,
    month_range,
)
from apps.datastore.services.evidence_store import (
    canonical_bytes,
    read_document,
    store_document,
)
from apps.portal.models import RocClockifyMonth

DETAIL_RECHECK = timedelta(days=7)


def _ordered(value):
    """Ignore transport ordering while preserving every summary field."""
    if isinstance(value, dict):
        return {k: _ordered(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((_ordered(v) for v in value), key=canonical_bytes)
    return value


def summary(client, workspace, group, month, end):
    """A missing count or duration never proves an empty unchanged month."""
    payload = build_month_payload(month, 1)
    payload.pop("detailedFilter")
    payload.pop("sortOrder")
    payload["summaryFilter"] = {"groups": ["PROJECT"], "sortColumn": "GROUP"}
    payload["dateRangeEnd"] = f"{end.isoformat()}T23:59:59.999"
    payload["userGroups"] = {
        "ids": [group],
        "contains": "CONTAINS",
        "status": "ALL",
    }
    response = client.post_workspace_summary(workspace, payload)
    if response.status_code >= 300:
        raise ClockifyRequestError(
            "No se pudo verificar el resumen ROC.",
            status_code=response.status_code,
        )
    body = response.json()
    totals = body.get("totals") if isinstance(body, dict) else None
    if not totals or any(
        totals[0].get(k) is None for k in ("entriesCount", "totalTime")
    ):
        raise ValueError("Resumen ROC incompleto: faltan registros o segundos.")
    count, seconds = int(totals[0]["entriesCount"]), int(totals[0]["totalTime"])
    if count < 0 or seconds < 0:
        raise ValueError("Resumen ROC con totales negativos.")
    digest = hashlib.sha256(
        canonical_bytes(_ordered(body.get("groupOne", [])))
    ).hexdigest()
    return count, seconds, digest


def download(client, workspace, group, end, progress):
    """Stage monthly evidence; publish it only with a complete annual cut."""
    from apps.portal.services.roc_clockify import (
        UnstableReportError,
        download_month,
    )

    now = timezone.now()
    months = month_range(date(2026, 1, 1), end)
    open_months, notes = months_open_by_lock(
        read_lock(client, workspace), timezone.localdate(), months
    )
    for note in notes:
        progress("ROC: " + note)
    saved = {
        r.month: r
        for r in RocClockifyMonth.objects.filter(
            workspace_id=workspace, group_id=group
        )
    }
    general = {
        m: stamp.isoformat()
        for m, stamp in ClockifyMonthSync.objects.values_list(
            "month", "synced_at"
        )
    }
    staged, entries = [], {}
    reused = downloaded = 0
    for index, month in enumerate(months, 1):
        last = min(
            end,
            month.replace(day=calendar.monthrange(month.year, month.month)[1]),
        )
        old = saved.get(month)
        can_reuse = bool(
            old
            and old.end_date == last
            and month not in open_months
            and timedelta(0) <= now - old.detailed_at < DETAIL_RECHECK
            and old.general_stamp == general.get(month, "")
        )
        verified = None
        if can_reuse:
            try:
                verified = summary(client, workspace, group, month, last)
            except (ClockifyRequestError, ValueError):
                progress(
                    f"ROC {month:%Y-%m}: resumen no verificable; "
                    "revisando detalle."
                )
            if verified == (old.entries, old.seconds, old.summary_digest):
                raw = read_document(old.raw_document)
                monthly = {
                    key: (
                        row,
                        build_entry(row, month, ZoneInfo(REPORT_TIMEZONE)),
                    )
                    for key, row in raw.items()
                }
                if (
                    len(monthly) != old.entries
                    or sum(e.duration_seconds for _, e in monthly.values())
                    != old.seconds
                ):
                    raise ValueError(
                        "Evidencia ROC local no concilia; "
                        "requiere revisión completa."
                    )
                reused += 1
                staged.append((old, None, {"verified_at": now}))
                progress(
                    f"ROC {index}/{len(months)} · {month:%Y-%m}: "
                    f"{len(monthly)} registros verificados; "
                    "detalle reutilizado."
                )
            else:
                can_reuse = False
        if not can_reuse:
            for attempt in range(1, 4):
                try:
                    monthly = download_month(
                        client, workspace, group, month, last
                    )
                    try:
                        verified = summary(
                            client, workspace, group, month, last
                        )
                    except (ClockifyRequestError, ValueError):
                        verified = None
                        progress(
                            f"ROC {month:%Y-%m}: detalle completo; "
                            "resumen pendiente, sin reutilización futura."
                        )
                        break
                    if verified[:2] != (
                        len(monthly),
                        sum(e.duration_seconds for _, e in monthly.values()),
                    ):
                        raise UnstableReportError(
                            f"Detalle y resumen ROC difieren en {month:%Y-%m}."
                        )
                    break
                except UnstableReportError as error:
                    if attempt == 3:
                        raise ValueError(
                            f"{error} No se publicó el corte tras 3 intentos."
                        ) from error
                    progress(
                        f"ROC {month:%Y-%m}: reintentando sólo este mes "
                        f"({attempt + 1}/3)."
                    )
            downloaded += 1
            if verified is None:
                if old:
                    staged.append((old, None, {"invalidate": True}))
            else:
                count, seconds, digest = verified
                staged.append(
                    (
                        old,
                        {key: raw for key, (raw, _) in monthly.items()},
                        {
                            "workspace_id": workspace,
                            "group_id": group,
                            "month": month,
                            "end_date": last,
                            "entries": count,
                            "seconds": seconds,
                            "summary_digest": digest,
                            "detailed_at": now,
                            "verified_at": now,
                            "general_stamp": general.get(month, ""),
                        },
                    )
                )
            progress(
                f"ROC {index}/{len(months)} · {month:%Y-%m}: "
                f"{len(monthly)} registros descargados."
            )
        if entries.keys() & monthly.keys():
            raise ValueError("ID duplicado entre meses de Clockify.")
        entries.update(monthly)
    progress(
        f"ROC: {downloaded} meses descargados, "
        f"{reused} reutilizados tras verificación."
    )
    return entries, staged


def publish(staged):
    """Publish inside the annual transaction, rolling back on any error."""
    for previous, raw, values in staged:
        if raw is None:
            if values.get("invalidate"):
                RocClockifyMonth.objects.filter(pk=previous.pk).delete()
            else:
                RocClockifyMonth.objects.filter(pk=previous.pk).update(**values)
        else:
            values["raw_document"] = store_document(
                {
                    key: {
                        k: v
                        for k, v in row.items()
                        if k
                        not in {"userCustomFields", "customFields", "userEmail"}
                    }
                    for key, row in raw.items()
                }
            )
            identity = {
                k: values.pop(k) for k in ("workspace_id", "group_id", "month")
            }
            RocClockifyMonth.objects.update_or_create(
                **identity, defaults=values
            )

"""Fecha de cierre del bloque desde las transiciones de sus épicas."""

from datetime import datetime

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.datastore.models import AzureWorkItem
from apps.portal.services.inventory_metrics_core import (
    EPIC_TERMINAL,
    scope_tokens,
)


def terminal_time(fields):
    """Sólo fechas explícitas de cierre/cambio de estado, nunca ChangedDate."""
    if str(fields.get("System.State", "")).upper() not in EPIC_TERMINAL:
        return None
    moments = []
    for key in (
        "Microsoft.VSTS.Common.ClosedDate",
        "Microsoft.VSTS.Common.ResolvedDate",
        "Microsoft.VSTS.Common.StateChangeDate",
    ):
        raw = fields.get(key)
        value = (
            raw if isinstance(raw, datetime) else parse_datetime(str(raw or ""))
        )
        if value:
            moments.append(
                value
                if timezone.is_aware(value)
                else timezone.make_aware(value)
            )
    return max(moments) if moments else None


def block_completion_date(block):
    """Usa las mismas épicas publicadas y sólo detalles de igual versión."""
    metric = block.row.get("eva_metrics") or {}
    if not metric.get("closed") or not metric.get("closure_confirmed"):
        return None
    evidence = (
        block.source.resolved_payload()
        .get("summary", {})
        .get("eva_evidence", {})
    )
    aliases = metric.get("scope_aliases") or [block.scope]
    epics = []
    for item in evidence.get("work_items", []):
        fields = item.get("fields") or {}
        tokens = scope_tokens(str(fields.get("System.IterationPath", "")))
        matches = any(
            tokens == ({alias} if alias != "BASE" else set())
            for alias in aliases
        )
        if (
            matches
            and str(fields.get("System.WorkItemType", "")).upper() == "EPIC"
        ):
            epics.append((item.get("id") or fields.get("System.Id"), fields))
    if not epics:
        return None
    details = {
        row.work_item_id: row.payload.get("fields") or {}
        for row in AzureWorkItem.objects.filter(
            project__name=block.source.name,
            kind="panel",
            work_item_id__in=[identifier for identifier, _ in epics],
        )
    }
    moments = []
    for identifier, fields in epics:
        value = terminal_time(fields)
        if value is None:
            extra = details.get(identifier, {})
            same_version = all(
                extra.get(key) == fields.get(key) and fields.get(key)
                for key in (
                    "System.State",
                    "System.IterationPath",
                    "System.ChangedDate",
                )
            )
            value = terminal_time(extra) if same_version else None
        if (
            value is None
            or timezone.localtime(value).date() > block.source.extraction.cut
        ):
            return None
        moments.append(value)
    return timezone.localtime(max(moments)).date().isoformat()

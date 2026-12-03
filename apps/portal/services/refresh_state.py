"""Database admission and fenced status for bounded background refreshes."""

from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from django.db import transaction
from django.utils import timezone

from apps.datastore.services.locks import sync_lock
from apps.portal.models import DashboardRefresh
from apps.portal.services import financial_results, operational_results

ACTIVE = ("queued", "running")


def enabled() -> bool:
    """Share status as soon as either prepared-report mode is adopted."""
    return financial_results.enabled() or operational_results.enabled()


def status(key: str) -> dict[str, Any]:
    """Read live state only; abandoned or expired work is not still running."""
    row = DashboardRefresh.objects.filter(
        pk=key, expires_at__gt=timezone.now()
    ).first()
    if row is None:
        return {"state": "idle"}
    result = {"state": row.state}
    if row.state == "ready":
        return {**result, "partial": row.partial}
    return result


def claim(key: str, ttl: int, limit: int) -> tuple[UUID | None, dict[str, Any]]:
    """Coalesce across processes and bound the shared active queue."""
    with sync_lock("portal:refresh:admission", 30) as acquired:
        if not acquired:
            current = status(key)
            return None, current if current["state"] in ACTIVE else {
                "state": "busy"
            }
        with transaction.atomic():
            now = timezone.now()
            active = DashboardRefresh.objects.filter(
                state__in=ACTIVE, expires_at__gt=now
            )
            if active.filter(pk=key).exists():
                return None, status(key)
            if active.count() >= limit:
                return None, {"state": "busy"}
            token = uuid4()
            DashboardRefresh.objects.update_or_create(
                pk=key,
                defaults={
                    "token": token,
                    "state": "queued",
                    "partial": False,
                    "expires_at": now + timedelta(seconds=ttl),
                },
            )
            return token, {"state": "queued"}


def transition(
    key: str, token: UUID, state: str, ttl: int, *, partial: bool = False
) -> bool:
    """A timed-out worker cannot overwrite a later claim for its period."""
    previous = {"running": ("queued",), "ready": ("running",), "failed": ACTIVE}
    if state not in previous:
        raise ValueError("Invalid refresh transition")
    now = timezone.now()
    return bool(
        DashboardRefresh.objects.filter(
            pk=key, token=token, state__in=previous[state], expires_at__gt=now
        ).update(
            state=state,
            partial=partial if state == "ready" else False,
            expires_at=now + timedelta(seconds=ttl),
            updated_at=now,
        )
    )

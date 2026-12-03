"""Database storage for prompts and bounded service response reuse."""

import hashlib
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.portal.models import ServiceResult
from apps.portal.services.operational_codec import decode, encode
from core.data_cache import make_key


class DatabaseResults:
    """Share values across processes without filesystem or memory fallback."""

    def __init__(self, namespace: str) -> None:
        self.namespace = namespace

    def key(self, key: str) -> str:
        """Scope identifiers to this installation without storing secrets."""
        scope = (
            settings.GOOGLE_SPREADSHEET_ID,
            settings.AZURE_DEVOPS_ORGANIZATION,
            settings.CLOCKIFY_WORKSPACE_ID,
        )
        identity = make_key(key, "", 1)
        return hashlib.sha256(
            repr((self.namespace, scope, identity)).encode("utf-8")
        ).hexdigest()

    def get(self, key: str, default: Any = None) -> Any:
        """Expired values are unavailable, never silently renewed."""
        row = (
            ServiceResult.objects.filter(pk=self.key(key))
            .filter(
                Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
            )
            .first()
        )
        return decode(row.value) if row else default

    def set(self, key: str, value: Any, timeout: int | None = None) -> None:
        """Keep the original timeout; permanent prompts have no expiry."""
        ServiceResult.objects.update_or_create(
            key=self.key(key),
            defaults={
                "namespace": self.namespace,
                "value": encode(value),
                "expires_at": timezone.now() + timedelta(seconds=timeout)
                if timeout is not None
                else None,
            },
        )

    def delete(self, key: str) -> bool:
        """Delete only the exact scoped value, never unrelated projections."""
        return bool(ServiceResult.objects.filter(pk=self.key(key)).delete()[0])

    @transaction.atomic
    def import_prompt(self, key: str, value: str) -> bool:
        """Legacy migration never replaces an already edited DB prompt."""
        _, created = ServiceResult.objects.get_or_create(
            key=self.key(key),
            defaults={
                "namespace": self.namespace,
                "value": encode(value),
                "expires_at": None,
            },
        )
        return created


def service_store(namespace: str, legacy: Any) -> Any:
    """Preserve the disabled-store execution path for compatibility."""
    from apps.portal.services.operational_results import enabled

    return DatabaseResults(namespace) if enabled() else legacy

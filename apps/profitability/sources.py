"""Independent imports; no legacy catalogs, revisions or prepared writes."""

import hashlib
import json
from typing import Any

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.profitability.models import Account, SourceSnapshot
from core.exceptions import DashboardError
from core.sheets.source_domains import profitability_source
from core.utils.text import normalize_name, to_text


def client_rows(rows: Any) -> dict[str, tuple[str, int]]:
    """Validate the supplied name column without guessing account mappings."""
    if (
        not isinstance(rows, list)
        or not rows
        or not rows[0]
        or normalize_name(rows[0][0]) != "cliente"
    ):
        raise DashboardError("Clientes requiere el encabezado Cliente.")
    names = {}
    for number, row in enumerate(rows[1:], start=2):
        name = " ".join(to_text(row[0]).split()) if row else ""
        key = " ".join(normalize_name(name).split())
        if not key or key in {"(no value)", "no value", "n/a", "na", "-"}:
            continue
        if name.startswith("#") or len(name) > 255:
            raise DashboardError(f"Clientes: nombre inválido en fila {number}.")
        names.setdefault(key, (name, number))
    if not names:
        raise DashboardError("Clientes no contiene nombres válidos.")
    return names


@transaction.atomic
def save_source(name: str, rows: Any) -> SourceSnapshot:
    """Publish only this module's validated input and account identities."""
    if name == "Estimacion_operativa":
        from apps.profitability.operational_estimates import import_estimates

        return import_estimates(rows)
    if not profitability_source(name):
        raise ValueError("Fuente no registrada en Rentabilidad.")
    names = client_rows(rows)
    fingerprint = hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()
    previous = (
        SourceSnapshot.objects.select_for_update().filter(pk=name).first()
    )
    revision = (
        previous.revision
        + int(previous.fingerprint != fingerprint or bool(previous.error))
        if previous
        else 1
    )
    source, _ = SourceSnapshot.objects.update_or_create(
        name=name,
        defaults={
            "rows": rows,
            "fingerprint": fingerprint,
            "revision": revision,
            "synced_at": timezone.now(),
            "error": "",
        },
    )
    for key, (label, number) in names.items():
        Account.objects.update_or_create(
            key=key,
            defaults={
                "name": label,
                "source": source,
                "source_row": number,
                "active": True,
            },
        )
    Account.objects.filter(source=source).exclude(key__in=names).update(
        active=False
    )
    return source


def unavailable(name: str, error: str = "") -> None:
    """Retain evidence and identities if the remote tab disappears."""
    message = error or f"La hoja {name} no está disponible en la fuente."
    source, created = SourceSnapshot.objects.get_or_create(
        name=name,
        defaults={
            "rows": [],
            "fingerprint": hashlib.sha256(b"[]").hexdigest(),
            "synced_at": timezone.now(),
            "error": message,
        },
    )
    if not created:
        SourceSnapshot.objects.filter(pk=name).exclude(error=message).update(
            error=message, revision=F("revision") + 1
        )


def catalog(scope: Any) -> dict[str, Any]:
    """Expose scoped module identities without treating names as mappings."""
    source = SourceSnapshot.objects.filter(pk="Clientes").first()
    return {
        "source": "Clientes",
        "revision": source.revision if source else None,
        "error": source.error if source else "Catálogo pendiente de importar.",
        "accounts": [
            {
                "id": str(account.pk),
                "name": account.name,
                "external_id": account.external_id or None,
                "source_row": account.source_row,
            }
            for account in Account.objects.filter(active=True).order_by("name")
            if scope.allows_account(account.name)
        ],
    }

"""Database ownership, lossless import and audited record mutations."""

import hashlib
import json
from collections.abc import Callable
from copy import deepcopy
from typing import Any

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import F

from apps.datastore.models import SheetSnapshot
from apps.portal.models import (
    AiArtifact,
    CaptureChange,
    CaptureCollection,
    ProjectCapture,
)
from apps.portal.services.capture_schema import AI_COLLECTIONS, COLLECTIONS
from core.exceptions import DashboardError


def enabled() -> bool:
    """Cutover is explicit and requires a verified import first."""
    return bool(getattr(settings, "PROJECT_CAPTURES_DATABASE_ENABLED", False))


def checksum(value: Any) -> str:
    """Hash exact order, blank cells and native JSON types."""
    return hashlib.sha256(
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            cls=DjangoJSONEncoder,
        ).encode("utf-8")
    ).hexdigest()


def record_model(name: str) -> Any:
    """Histories and project captures have separate indexed record tables."""
    if name not in COLLECTIONS:
        raise DashboardError(
            "La colección no pertenece a las capturas locales."
        )
    return AiArtifact if name in AI_COLLECTIONS else ProjectCapture


def identity_fields(headers: list[Any], cells: list[Any]) -> dict[str, str]:
    """Index native project/UID fields without rewriting their values."""
    pairs = dict(zip((str(h).strip() for h in headers), cells, strict=False))
    return {
        "uid": str(pairs.get("UID") or ""),
        "project_id": str(
            pairs.get("ID_Proyecto") or pairs.get("Proyecto") or ""
        ),
    }


def read_collection(collection: CaptureCollection) -> list[list[Any]]:
    """Reconstruct the compatibility interface from individual DB records."""
    if not collection.present:
        return []
    records = list(
        record_model(collection.name)
        .objects.filter(collection=collection)
        .order_by("position")
        .values_list("cells", flat=True)
    )
    return ([collection.headers] if collection.has_header else []) + records


@transaction.atomic
def load_all() -> dict[str, list[list[Any]]]:
    """No fallback to old copies after a collection has moved to the DB."""
    collections = dict(
        CaptureCollection.objects.select_for_update().in_bulk(COLLECTIONS)
    )
    missing = set(COLLECTIONS) - collections.keys()
    if missing:
        raise DashboardError(
            "Falta importar las capturas a la base: "
            + ", ".join(sorted(missing))
        )
    rows = {
        name: ([c.headers] if c.has_header else [])
        for name, c in collections.items()
        if c.present
    }
    for model in (ProjectCapture, AiArtifact):
        for name, cells in (
            model.objects.filter(collection_id__in=rows)
            .order_by("collection_id", "position")
            .values_list("collection_id", "cells")
        ):
            rows[name].append(cells)
    return rows


def overlay(rows: dict[str, Any]) -> None:
    """Replace migrated values and stale pending flags in a local read set."""
    if not enabled():
        return
    values = load_all()
    for name in COLLECTIONS:
        rows.pop(name, None)
    rows.update(values)
    catalog = dict(rows.get("__sheet_ids__", {}))
    for name in COLLECTIONS:
        catalog.pop(name, None)
    catalog.update(dict.fromkeys(values, "database"))
    rows["__sheet_ids__"] = catalog
    for marker in (
        "__aer_manual_pending__",
        "__ixs_manual_pending__",
        "__ai_sources_pending__",
    ):
        rows[marker] = {
            k: v
            for k, v in rows.get(marker, {}).items()
            if k not in COLLECTIONS
        }


def fingerprint(names: set[str]) -> list[tuple[str, int]]:
    """Invalidate dependent projections without touching financial sources."""
    return (
        list(
            CaptureCollection.objects.filter(name__in=names)
            .order_by("name")
            .values_list("name", "revision")
        )
        if enabled() and names
        else []
    )


@transaction.atomic
def import_snapshots(*, apply: bool = False) -> dict[str, Any]:
    """Never overwrite a collection already owned by the database."""
    sources = {
        s.name: s for s in SheetSnapshot.objects.filter(name__in=COLLECTIONS)
    }
    catalog = SheetSnapshot.objects.filter(name="__sheet_ids__").first()
    known = catalog.rows if catalog and isinstance(catalog.rows, dict) else {}
    owned = set(CaptureCollection.objects.values_list("name", flat=True))
    missing = set(known).intersection(COLLECTIONS) - sources.keys() - owned
    if missing:
        raise DashboardError(
            "Falta descargar la copia inicial: " + ", ".join(sorted(missing))
        )
    markers = SheetSnapshot.objects.filter(
        name__in=[
            "__aer_manual_pending__",
            "__ixs_manual_pending__",
            "__ai_sources_pending__",
        ]
    )
    pending = set().union(
        *(
            set(s.rows).intersection(COLLECTIONS) - owned
            for s in markers
            if isinstance(s.rows, dict)
        )
    )
    if pending:
        raise DashboardError(
            "Confirma las últimas escrituras antes de importar: "
            + ", ".join(sorted(pending))
        )
    report = []
    for name, category in COLLECTIONS.items():
        previous = CaptureCollection.objects.filter(pk=name).first()
        if previous:
            report.append(
                {
                    "name": name,
                    "state": "already_imported",
                    "rows": previous.source_rows,
                }
            )
            continue
        source = sources.get(name)
        values = deepcopy(source.rows) if source else []
        if not isinstance(values, list) or any(
            not isinstance(r, list) for r in values
        ):
            raise DashboardError(f"La fuente {name} no contiene filas válidas.")
        digest = checksum(values)
        count = max(0, len(values) - 1)
        report.append(
            {
                "name": name,
                "state": "imported" if apply else "preview",
                "rows": count,
                "checksum": digest,
            }
        )
        if not apply:
            continue
        collection = CaptureCollection.objects.create(
            name=name,
            category=category,
            headers=values[0] if values else [],
            present=source is not None,
            has_header=bool(values),
            source_observed_at=source.synced_at if source else None,
            source_checksum=digest,
            source_rows=count,
        )
        model = record_model(name)
        model.objects.bulk_create(
            [
                model(
                    collection=collection,
                    position=position,
                    cells=row,
                    **identity_fields(collection.headers, row),
                )
                for position, row in enumerate(values[1:], start=2)
            ],
            batch_size=250,
        )
        if checksum(read_collection(collection)) != digest:
            raise DashboardError(f"La verificación de {name} no coincide.")
        CaptureChange.objects.create(
            collection=collection,
            revision=0,
            operation="import",
            actor="snapshot-import",
            before=None,
            after={"rows": count, "checksum": digest},
        )
    return {
        "collections": report,
        "rows": sum(r["rows"] for r in report),
        "applied": apply,
    }


@transaction.atomic
def mutate(
    name: str,
    expected: int,
    operation: str,
    change: Callable[[list[list[Any]]], Any],
    actor: str = "",
) -> tuple[Any, int, list[list[Any]]]:
    """Lock, reject stale edits and audit each changed record atomically."""
    from apps.portal.services.capture_actor import current_actor

    actor = actor or current_actor()
    collection = CaptureCollection.objects.select_for_update().get(pk=name)
    if collection.revision != expected:
        raise DashboardError(
            "El registro cambió; vuelve a cargar antes de guardar."
        )
    before = read_collection(collection)
    values = deepcopy(before)
    result = change(values)
    if before == values and collection.present:
        return result, expected, values
    collection.revision += 1
    model = record_model(name)
    old_records = list(model.objects.filter(collection=collection))
    unused = {r.pk: r for r in old_records}
    headers = values[0] if values else []
    offset = len(old_records) + len(values) + 10
    model.objects.filter(collection=collection).update(
        position=F("position") + offset
    )
    for position, row in enumerate(values[1:], start=2):
        fields = identity_fields(headers, row)
        previous = next((r for r in unused.values() if r.cells == row), None)
        if previous is None and fields["uid"]:
            previous = next(
                (r for r in unused.values() if r.uid == fields["uid"]), None
            )
        if previous is None and not fields["uid"]:
            previous = next(
                (r for r in unused.values() if r.position == position), None
            )
        if previous:
            unused.pop(previous.pk)
        old_cells = previous.cells if previous else None
        record = previous or model(collection=collection, position=position)
        record.cells = row
        record.position = position
        for key, value in fields.items():
            setattr(record, key, value)
        if previous and old_cells == row:
            record.save(update_fields=["position", "uid", "project_id"])
        else:
            record.save()
        if old_cells != row:
            CaptureChange.objects.create(
                collection=collection,
                revision=collection.revision,
                operation=operation,
                record_key=str(record.pk),
                actor=actor,
                before=old_cells,
                after=row,
            )
    for record in unused.values():
        CaptureChange.objects.create(
            collection=collection,
            revision=collection.revision,
            operation="delete",
            record_key=str(record.pk),
            actor=actor,
            before=record.cells,
            after=None,
        )
        record.delete()
    if collection.headers != headers or not collection.present:
        CaptureChange.objects.create(
            collection=collection,
            revision=collection.revision,
            operation="schema",
            actor=actor,
            before=collection.headers,
            after=headers,
        )
    collection.headers = headers
    collection.has_header = bool(values)
    collection.present = True
    collection.save(
        update_fields=["headers", "has_header", "present", "revision"]
    )
    return result, collection.revision, values

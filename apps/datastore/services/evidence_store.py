"""Lossless source documents; original observations keep their identities."""

import hashlib
import json
import zlib
from typing import Any

CODEC = "json-zlib-v1"


def canonical_bytes(value: Any) -> bytes:
    """Stable JSON representation without rounding or omitted source fields."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def store_document(value: Any, model: Any = None) -> Any:
    """Reuse identical content; validate an existing hash before reusing it."""
    if model is None:
        from apps.datastore.models import EvidenceDocument

        model = EvidenceDocument
    raw = canonical_bytes(value)
    digest = hashlib.sha256(raw).hexdigest()
    document, _ = model.objects.get_or_create(
        digest=digest,
        defaults={
            "codec": CODEC,
            "content": zlib.compress(raw, level=6),
            "raw_bytes": len(raw),
        },
    )
    if document_bytes(document) != raw:
        raise ValueError("Source document digest collision")
    return document


def document_bytes(document: Any) -> bytes:
    """Verify stored bytes without repeatedly parsing/serializing large JSON."""
    if document.codec != CODEC:
        raise ValueError("Unsupported source document codec")
    raw = zlib.decompress(bytes(document.content))
    if (
        len(raw) != document.raw_bytes
        or hashlib.sha256(raw).hexdigest() != document.digest
    ):
        raise ValueError("Source document integrity check failed")
    return raw


def read_document(document: Any) -> Any:
    """Reject missing or damaged evidence instead of returning empty data."""
    return json.loads(document_bytes(document))


def source_payload(source: Any) -> Any:
    """Inline content supports old rows and explicit administrative edits."""
    if source.payload or not source.payload_document_id:
        return source.payload
    cached = getattr(source, "_resolved_document", None)
    if cached is None or cached[0] != source.payload_document_id:
        cached = (
            source.payload_document_id,
            read_document(source.payload_document),
        )
        source._resolved_document = cached
    return cached[1]


def source_storage(value: Any) -> dict[str, Any]:
    """Storage fields for an observation with fully recoverable content."""
    return {"payload": {}, "payload_document": store_document(value)}

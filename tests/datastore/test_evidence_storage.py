"""Lossless storage, integrity and legacy Genesis export compatibility."""

import json
from datetime import date
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.datastore.models import (
    EvaAzureSource,
    EvaExtraction,
    EvidenceDocument,
)
from apps.datastore.services.evidence_store import (
    read_document,
    source_storage,
    store_document,
)
from apps.datastore.services.genesis_export import _columns, _line

pytestmark = pytest.mark.django_db


def source(payload):
    return EvaAzureSource.objects.create(
        extraction=EvaExtraction.objects.create(
            cut=date(2026, 11, 28), started_at=timezone.now(), published=True
        ),
        azure_id="azure-project",
        name="Proyecto",
        **payload,
    )


def test_equal_documents_reuse_storage_without_mutating_observations():
    value = {"summary": {"name": "México", "hours": 1.234567, "items": [1, 2]}}
    one = source(source_storage(value))
    two = source(source_storage(value))
    assert EvidenceDocument.objects.count() == 1
    assert one.pk != two.pk
    assert one.payload_document_id == two.payload_document_id
    assert one.resolved_payload() == two.resolved_payload() == value
    assert one.payload == {}


def test_legacy_rows_and_explicit_edits_still_read_the_original_value():
    row = source({"payload": {"original": 1}})
    assert row.resolved_payload() == {"original": 1}
    row.payload_document = store_document({"original": 1})
    row.payload = {"corrected": 2}
    row.save()
    row.refresh_from_db()
    assert row.resolved_payload() == {"corrected": 2}


def test_corrupt_or_unknown_document_is_never_hidden_as_empty_data():
    doc = store_document({"original": 1})
    doc.raw_bytes += 1
    with pytest.raises(ValueError, match="integrity"):
        read_document(doc)
    doc.codec = "unsupported"
    with pytest.raises(ValueError, match="codec"):
        read_document(doc)


def test_compaction_is_explicit_resumable_and_idempotent():
    value = {"summary": {"items": ["same"] * 100}}
    first = source({"payload": value})
    second = source({"payload": value})
    call_command("compact_source_storage", stdout=StringIO())
    first.refresh_from_db()
    assert first.payload == value
    call_command(
        "compact_source_storage", apply=True, batch_size=1, stdout=StringIO()
    )
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.resolved_payload() == second.resolved_payload() == value
    assert first.payload == second.payload == {}
    assert EvidenceDocument.objects.count() == 1
    call_command("compact_source_storage", apply=True, stdout=StringIO())
    assert EvidenceDocument.objects.count() == 1


def test_genesis_export_preserves_original_columns_and_content():
    value = {"summary": {"name": "Árbol", "ratio": 0.123456789}}
    row = source({"payload": value})
    before = _line(EvaAzureSource, row)
    columns = _columns(EvaAzureSource)
    call_command("compact_source_storage", apply=True, stdout=StringIO())
    row.refresh_from_db()
    assert _line(EvaAzureSource, row) == before
    assert _columns(EvaAzureSource) == columns
    assert "payload_document_id" not in json.loads(before)

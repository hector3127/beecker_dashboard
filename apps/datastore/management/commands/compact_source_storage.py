"""Compact legacy EVA sources without changing their logical contents."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.datastore.models import EvaAzureSource
from apps.datastore.services.evidence_store import (
    read_document,
    store_document,
)


class Command(BaseCommand):
    """Explicit, resumable conversion; observation IDs and dates stay intact."""

    help = "Deduplicate/compress original EVA documents, preserving every cut."

    def add_arguments(self, parser):
        """Require explicit application; default prints pending row counts."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--batch-size", type=int, default=32)

    def handle(self, *args, **options):
        """Validate round-trip equality before clearing each inline payload."""
        size = options["batch_size"]
        if not 1 <= size <= 500:
            raise CommandError("batch-size must be between 1 and 500")
        source = EvaAzureSource.objects.exclude(payload={}).order_by("pk")
        pending = source.count()
        self.stdout.write(f"Inline source rows: {pending}")
        if not options["apply"]:
            return
        count = 0
        while True:
            with transaction.atomic():
                rows = list(source.select_for_update()[:size])
                if not rows:
                    break
                for row in rows:
                    document = store_document(row.payload)
                    if read_document(document) != row.payload:
                        raise CommandError("Source round-trip mismatch")
                    row.payload_document = document
                    row.payload = {}
                EvaAzureSource.objects.bulk_update(
                    rows, ["payload", "payload_document"], batch_size=size
                )
            count += len(rows)
            if count % 256 == 0:
                self.stdout.write(f"Compacted {count}/{pending}")
        self.stdout.write(self.style.SUCCESS(f"Compacted source rows: {count}"))

"""Import the HR master in its own domain, without changing current reports."""

import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.datastore.services.locks import sync_lock
from apps.profitability.sources import unavailable
from apps.profitability.workforce import (
    prepare_workforce,
    read_workforce,
    save_workforce,
    source_name,
)
from core.exceptions import DashboardError


class Command(BaseCommand):
    """Refresh the isolated workforce source and report coverage only."""

    help = "Importa Planilla Máster en tablas propias, con alcance desde 2026."

    def add_arguments(self, parser):
        """Accept an explicit source and a nonpublishing preview."""
        parser.add_argument("--spreadsheet-id", default="")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        """Read and validate all tabs before publishing their revision."""
        spreadsheet_id = (
            options["spreadsheet_id"] or settings.PLANILLA_MASTER_SPREADSHEET_ID
        )
        if not spreadsheet_id:
            raise CommandError(
                "Configura PLANILLA_MASTER_SPREADSHEET_ID "
                "o usa --spreadsheet-id."
            )
        with sync_lock("profitability:workforce", 1800) as acquired:
            if not acquired:
                raise CommandError(
                    "Otra importación de Planilla Máster sigue en curso."
                )
            try:
                sheets = read_workforce(spreadsheet_id)
                if options["dry_run"]:
                    plan = prepare_workforce(sheets)
                    self.stdout.write(
                        json.dumps(
                            {
                                "preview": True,
                                "people": len(plan["people"]),
                                "periods": len(plan["periods"]),
                                "changes": len(plan["changes"]),
                            }
                        )
                    )
                    return
                summary = save_workforce(spreadsheet_id, sheets)
            except DashboardError as error:
                if not options["dry_run"]:
                    unavailable(source_name(spreadsheet_id), str(error))
                raise CommandError(str(error)) from error
        self.stdout.write(
            "Planilla Máster: " + json.dumps(summary, ensure_ascii=False)
        )

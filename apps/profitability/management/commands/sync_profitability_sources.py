"""Synchronize only the new module's sources."""

from django.core.management.base import BaseCommand, CommandError

from apps.datastore.services.sheet_sync import sync_sheets
from core.sheets.factory import build_sheet_repository
from core.sheets.source_domains import PROFITABILITY_SHEETS


class Command(BaseCommand):
    """Never invoke legacy catalogs or legacy report preparation."""

    help = "Actualiza sólo las fuentes propias de Rentabilidad de cuentas."

    def handle(self, *args, **options):
        """Store independent sources from the configured workbook."""
        saved = sync_sheets(
            build_sheet_repository(use_store=False), PROFITABILITY_SHEETS
        )
        missing = set(PROFITABILITY_SHEETS).difference(saved)
        if missing:
            raise CommandError(
                "Fuentes de Rentabilidad pendientes: "
                + ", ".join(sorted(missing))
            )
        self.stdout.write(f"Rentabilidad: {len(saved)} fuentes guardadas.")

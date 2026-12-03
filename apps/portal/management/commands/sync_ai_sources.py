"""Synchronize AI history/configuration without calling AI or writing Google."""

from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction

from apps.portal.services.account_source_actions import write_lock
from apps.portal.services.aer_source_actions import mirror
from apps.portal.services.ai_sheet_sources import SHEETS, pending
from core.exceptions import DashboardError
from core.sheets.factory import build_sheet_repository
from core.sheets.store_read_cache import SHEET_IDS_NAME


class Command(BaseCommand):
    """Import only the existing AI sheets; keep other sources unchanged."""

    help = "Sincroniza historiales y configuración IA/Drive desde Sheets."

    def add_arguments(self, parser: CommandParser) -> None:
        """Apply explicitly; never create missing remote sheets."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        """Hold the normal source lock and confirm imported source values."""
        if not options["apply"]:
            self.stdout.write("Sólo lectura. Usa --apply para sincronizar IA.")
            return
        saved = missing = 0
        failures = []
        with write_lock(20):
            repository = build_sheet_repository(use_store=False)
            catalog = repository.sheet_ids()
            for name in SHEETS:
                if name not in catalog:
                    missing += 1
                    self.stdout.write(f"{name}: no existe en origen.")
                    continue
                try:
                    values = repository.read_values(name)
                    with transaction.atomic():
                        mirror(name, values)
                        pending(name, clear=True)
                    saved += 1
                    self.stdout.write(
                        f"{name}: {max(0, len(values) - 1)} filas."
                    )
                except DashboardError:
                    failures.append(name)
            mirror(SHEET_IDS_NAME, catalog)
        self.stdout.write(
            f"IA: {saved} hojas guardadas; {missing} ausentes; "
            f"{len(failures)} pendientes."
        )
        if failures:
            self.stderr.write("No se actualizaron: " + ", ".join(failures))

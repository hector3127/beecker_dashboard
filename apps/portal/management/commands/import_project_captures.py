"""Explicit lossless cutover from synchronized snapshots to record tables."""

import json

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services.account_source_actions import write_lock
from apps.portal.services.capture_storage import import_snapshots
from core.exceptions import DashboardError


class Command(BaseCommand):
    """Preview by default; never contact or modify Google Sheets."""

    help = "Importa y verifica capturas e historiales IA desde la copia local."

    def add_arguments(self, parser):
        """Default to a read-only inventory."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Publish only after every collection passes the exact checksum."""
        try:
            with write_lock(20):
                result = import_snapshots(apply=options["apply"])
        except DashboardError as error:
            raise CommandError(error.detail) from error
        self.stdout.write(json.dumps(result, ensure_ascii=False))
        if options["apply"]:
            self.stdout.write(
                "Importación verificada. Activa "
                "PROJECT_CAPTURES_DATABASE_ENABLED=1 "
                "y reinicia el servidor. Las hojas originales siguen intactas."
            )

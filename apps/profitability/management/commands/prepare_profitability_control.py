"""Prepare the new module's budget and ID controls without provider writes."""

from django.core.management.base import BaseCommand, CommandError

from apps.datastore.services.locks import sync_lock
from apps.profitability.controls import prepare
from core.exceptions import DashboardError


class Command(BaseCommand):
    """Independent preparation; legacy reports and sources remain unchanged."""

    help = "Prepara cruce de IDs y presupuesto contra consumo en Rentabilidad."

    def handle(self, *args, **options):
        """Reuse shared entry selectors under a dedicated preparation lock."""
        with sync_lock("profitability:control", 7200) as acquired:
            if not acquired:
                raise CommandError("Otro control está en preparación.")
            try:
                saved = prepare(self.stdout.write)
            except (DashboardError, ValueError) as error:
                raise CommandError(str(error)) from error
        self.stdout.write(f"Control preparado: {len(saved.rows)} proyectos.")

"""Publish account burn results without invoking source-side writes."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import operational_results
from apps.portal.services.account_batch_results import prepare


class Command(BaseCommand):
    """Explicit local publication of native account consumption items."""

    help = "Prepara consumos de cuentas desde la base, sin escribir en MPB."

    def add_arguments(self, parser):
        """Allow exact accounts; no writes without explicit application."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--cuenta", action="append", dest="clients")

    def handle(self, *args, **options):
        """Publish DB results without persisting closed burns to MPB."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar los consumos."
            )
            return
        self.stdout.write(str(prepare(clients=options["clients"])))

"""Prepare native accounts, portfolio and selected project dashboards."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import operational_results
from apps.portal.services.entity_prepared import prepare


class Command(BaseCommand):
    """Publish local results without downloading or editing business data."""

    help = "Prepara cuentas y proyectos desde las fuentes locales."

    def add_arguments(self, parser):
        """Allow exact accounts/project IDs; inspection remains read-only."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--cuenta", action="append", dest="clients")
        parser.add_argument("--proyecto", action="append", dest="projects")

    def handle(self, *args, **options):
        """Keep source writes out of account/project preparation."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar cuentas/proyectos."
            )
            return
        self.stdout.write(
            str(
                prepare(
                    clients=options["clients"], projects=options["projects"]
                )
            )
        )

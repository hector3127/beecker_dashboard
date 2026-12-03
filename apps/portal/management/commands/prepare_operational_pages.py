"""Prepare native Operations and DM page contexts from local sources."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import operational_results
from apps.portal.services.operational_pages import prepare_pages


class Command(BaseCommand):
    """Explicit publication; no source download or business writes."""

    help = "Prepare common Operations and Delivery Manager page contexts."

    def add_arguments(self, parser):
        """Keep inspection read-only unless application is explicit."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Prepare derived contexts without changing sources or access."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar las vistas."
            )
            return
        self.stdout.write(str(prepare_pages()))

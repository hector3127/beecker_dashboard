"""Prepare AER/T&M locally without touching remote manual sheets."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import operational_results
from apps.portal.services.aer_project_results import prepare


class Command(BaseCommand):
    """Explicit DB projection job, with read-only default."""

    def add_arguments(self, parser):
        """Optionally select exact project IDs."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--proyecto", action="append")

    def handle(self, *args, **options):
        """Only --apply publishes; the job never changes source schemas."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write("Sólo lectura. Usa --apply para preparar AER.")
            return
        self.stdout.write(str(prepare(projects=options["proyecto"])))

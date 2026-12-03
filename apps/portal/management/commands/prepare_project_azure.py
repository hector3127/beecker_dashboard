"""Prepare project Azure/RAID reads from synchronized full payloads."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import operational_results
from apps.portal.services.project_azure_results import prepare


class Command(BaseCommand):
    """Local derived results only; no HTTP or source writes in this job."""

    def add_arguments(self, parser):
        """Select exact IDs and require explicit publication."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--proyecto", action="append")

    def handle(self, *args, **options):
        """Keep an inspection invocation read-only."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write("Sólo lectura. Usa --apply para preparar Azure.")
            return
        self.stdout.write(str(prepare(projects=options["proyecto"])))

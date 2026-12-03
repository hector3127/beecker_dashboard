"""Prepare manual IXS project tabs from the synchronized local sources."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import operational_results
from apps.portal.services.ixs_project_results import prepare


class Command(BaseCommand):
    """Publish derived results only when explicitly requested."""

    def add_arguments(self, parser):
        """Optionally select exact project IDs."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--proyecto", action="append")

    def handle(self, *args, **options):
        """A preparation never executes source schema/resource migration."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write("Sólo lectura. Usa --apply para preparar IXS.")
            return
        self.stdout.write(str(prepare(projects=options["proyecto"])))

"""Prepare commercial summaries from local sources without HTTP or files."""

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import commercial_prepared, financial_results


class Command(BaseCommand):
    """Explicit publication for the executive commercial periods."""

    help = "Prepara resúmenes comerciales de periodos conocidos desde la base."

    def add_arguments(self, parser):
        """Keep inspection read-only unless explicitly applied."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Never download a replacement source while preparing."""
        if not financial_results.enabled():
            raise CommandError("FINANCIAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar Comercial."
            )
            return
        self.stdout.write(str(commercial_prepared.prepare_known_periods()))

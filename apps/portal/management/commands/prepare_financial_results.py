"""Publish persistent financial cuts using synchronized local sources."""

from datetime import date

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services import financial_results
from apps.portal.services.executive_period import ExecutivePeriod, applied


class Command(BaseCommand):
    """Explicit job entry point; no external downloads or shared file cache."""

    help = "Prepare financial results in the database for a selected period."

    def add_arguments(self, parser):
        """Require explicit application and allow an inclusive date range."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--desde")
        parser.add_argument("--hasta")
        parser.add_argument("--all-known", action="store_true")

    def handle(self, *args, **options):
        """Inspect or prepare a coherent financial period without network."""
        if not financial_results.enabled():
            raise CommandError("FINANCIAL_PREPARED_ENABLED must be enabled.")
        period = None
        if options["desde"] or options["hasta"]:
            try:
                first = date.fromisoformat(options["desde"] or "")
                last = date.fromisoformat(options["hasta"] or "")
            except ValueError as error:
                raise CommandError(
                    "Usa --desde y --hasta AAAA-MM-DD."
                ) from error
            if first > last or (last - first).days > 1096:
                raise CommandError("Elige un rango válido de hasta tres años.")
            period = ExecutivePeriod(first, last, "rango")
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar el corte."
            )
            return
        if options["all_known"]:
            results = financial_results.prepare_known_periods()
        else:
            with applied(period):
                results = [financial_results.prepare()]
        for result in results:
            self.stdout.write(str(result))

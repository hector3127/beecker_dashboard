"""Prepare monthly billability, investment and DM history locally."""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.portal.services import operational_results
from apps.portal.services.eva4_hours import resolve_month
from apps.portal.services.operational_details import prepare_details


class Command(BaseCommand):
    """Explicit job; never downloads source data or edits monthly closes."""

    help = "Prepare monthly billability, investment and DM history in the DB."

    def add_arguments(self, parser):
        """Select one synchronized month or known/current-year months."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--month")

    def handle(self, *args, **options):
        """Validate parameters before starting the preparation job."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        try:
            month = resolve_month(options["month"], timezone.localdate())
        except ValueError as error:
            raise CommandError(str(error)) from error
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar los detalles."
            )
            return
        self.stdout.write(
            str(
                prepare_details(
                    months=[month.strftime("%Y-%m")]
                    if options["month"]
                    else None
                )
            )
        )

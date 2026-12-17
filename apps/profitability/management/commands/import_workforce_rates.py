"""Explicitly label a local Master rates snapshot with its confirmed year."""

from django.core.management.base import BaseCommand, CommandError

from apps.datastore.services.locks import sync_lock
from apps.profitability.workforce_rates import import_rates
from core.exceptions import DashboardError


class Command(BaseCommand):
    """Retain annual rate revisions without altering historical reports."""

    help = "Guarda Master rates como tarifas estándar del año indicado."

    def add_arguments(self, parser):
        """Require the year; never infer it from January's calendar date."""
        parser.add_argument("--year", type=int, required=True)

    def handle(self, *args, **options):
        """Publish a confirmed annual snapshot from the synchronized sheet."""
        with sync_lock("profitability:annual-rates", 1800) as acquired:
            if not acquired:
                raise CommandError(
                    "Otra importación de tarifas sigue en curso."
                )
            try:
                schedule = import_rates(options["year"])
            except DashboardError as error:
                raise CommandError(str(error)) from error
        self.stdout.write(
            f"Tarifas {schedule.year}: {len(schedule.rates)} bandas; "
            f"revisión {schedule.revision}."
        )

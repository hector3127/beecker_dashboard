"""Explicit public USD quote synchronization, separate from page requests."""

import requests
from django.core.management.base import BaseCommand, CommandError

from apps.portal.services.commercial_prepared import sync_rates


class Command(BaseCommand):
    """Download a public quote without sending business data."""

    help = "Sincroniza la cotización USD vigente del mes actual."

    def add_arguments(self, parser):
        """Require explicit application before downloading."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Preserve the previous source if validation or downloading fails."""
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para sincronizar la cotización."
            )
            return
        try:
            result = sync_rates()
        except (
            requests.RequestException,
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
        ) as error:
            raise CommandError(
                "No se pudo sincronizar una cotización válida."
            ) from error
        if not result["ok"]:
            raise CommandError(result["error"])
        self.stdout.write("Cotización USD sincronizada.")

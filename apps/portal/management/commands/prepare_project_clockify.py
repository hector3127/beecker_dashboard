"""Publish local Clockify project sections without downloading source data."""

from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from apps.portal.services import operational_results
from apps.portal.services.project_clockify_results import prepare


class Command(BaseCommand):
    """Explicit application is required to prepare derived project results."""

    help = (
        "Prepara rango, etapas, registros y tareas de proyectos desde la base."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        """Allow exact project selections without implicit writes."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--proyecto", action="append", dest="projects")
        parser.add_argument("--solo-costos", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        """Calculate only from local sources; no writes without --apply."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar las pestañas."
            )
            return
        self.stdout.write(
            str(
                prepare(
                    projects=options["projects"],
                    sections=("cost",) if options["solo_costos"] else None,
                )
            )
        )

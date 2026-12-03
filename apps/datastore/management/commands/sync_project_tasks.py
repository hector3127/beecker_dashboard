"""Explicit source task synchronization, separated from project preparation."""

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from apps.datastore.services.locks import sync_lock
from apps.datastore.services.project_tasks_sync import (
    resolve_projects,
    sync_tasks,
)


class Command(BaseCommand):
    """Download known task catalogues without changing time entries."""

    help = "Sincroniza tareas Clockify de proyectos conocidos."

    def add_arguments(self, parser: CommandParser) -> None:
        """Default mode resolves local references without network or writes."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--proyecto", action="append", dest="projects")

    def handle(self, *args: Any, **options: Any) -> None:
        """Protect source publication with the existing shared reader lock."""
        if not options["apply"]:
            ids, errors = resolve_projects(options["projects"])
            self.stdout.write(
                f"Sólo lectura: {len(ids)} proyectos; "
                f"{len(errors)} pendientes. Usa --apply."
            )
            return
        if not settings.CLOCKIFY_API_KEY or not settings.CLOCKIFY_WORKSPACE_ID:
            raise CommandError("Clockify no está configurado.")
        with sync_lock("read-sources", 3 * 60 * 60) as acquired:
            if not acquired:
                raise CommandError(
                    "Otra sincronización de lecturas sigue en curso."
                )
            result = sync_tasks(options["projects"])
        self.stdout.write(str(result))
        if result["errors"]:
            raise CommandError(
                "La sincronización de tareas tiene pendientes; "
                "se conservan copias válidas."
            )

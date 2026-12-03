"""Nightly source synchronization followed by one local preparation pass."""

from django.core.management import BaseCommand, CommandError, call_command
from django.utils import timezone

from apps.datastore.services.locks import sync_lock
from apps.portal.services.prepared_refresh import refresh
from core.exceptions import DashboardError


class Command(BaseCommand):
    """Keep source ordering and independent failures visible."""

    help = "Actualiza fuentes generales y ROC y prepara el dashboard una vez."

    def handle(self, *args, **options):
        """The scheduler invokes this command Monday through Friday at 23:00."""
        day = timezone.localdate().isoformat()
        with sync_lock("dashboard:nightly", 6 * 60 * 60) as acquired:
            if not acquired:
                raise CommandError(
                    "Otra actualización completa sigue en curso."
                )
            failures = []
            for name, parameters in (
                ("sync_datastore", {"sin_preparar": True}),
                ("sync_roc_clockify", {"hasta": day, "sin_preparar": True}),
            ):
                try:
                    call_command(
                        name,
                        **parameters,
                        stdout=self.stdout,
                        stderr=self.stderr,
                    )
                except (CommandError, DashboardError, ValueError) as error:
                    failures.append(f"{name}: {error}")
            failures.extend(
                refresh(
                    lambda area, message: self.stdout.write(
                        f"{area}: {message}"
                    )
                )
            )
            if failures:
                raise CommandError("\n".join(dict.fromkeys(failures)))
            self.stdout.write(
                "Actualización completa terminada; "
                "revisa los avisos de datos pendientes."
            )

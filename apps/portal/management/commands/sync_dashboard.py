"""Nightly source synchronization followed by one local preparation pass."""

from time import perf_counter

from django.conf import settings
from django.core.management import BaseCommand, CommandError, call_command
from django.utils import timezone

from apps.datastore.services.locks import sync_lock
from apps.portal.services.prepared_refresh import refresh
from core.exceptions import DashboardError
from core.utils.job_timing import timed_stage


class Command(BaseCommand):
    """Keep source ordering and independent failures visible."""

    help = "Actualiza fuentes generales y ROC y prepara el dashboard una vez."

    def report(self, message):
        """Make progress visible immediately in console and redirected logs."""
        self.stdout.write(message)
        self.stdout.flush()

    def handle(self, *args, **options):
        """The scheduler invokes this command Monday through Friday at 23:00."""
        day = timezone.localdate().isoformat()
        started = perf_counter()
        with sync_lock("dashboard:nightly", 6 * 60 * 60) as acquired:
            if not acquired:
                raise CommandError(
                    "Otra actualización completa sigue en curso."
                )
            failures = []
            jobs = [
                ("sync_datastore", {"sin_preparar": True}),
                ("sync_profitability_commercial", {}),
                ("sync_roc_clockify", {"hasta": day, "sin_preparar": True}),
            ]
            if settings.PLANILLA_MASTER_SPREADSHEET_ID:
                jobs.append(("sync_workforce", {}))
            for name, parameters in jobs:
                try:
                    with timed_stage(self.report, name):
                        call_command(
                            name,
                            **parameters,
                            stdout=self.stdout,
                            stderr=self.stderr,
                        )
                except (CommandError, DashboardError, ValueError) as error:
                    failures.append(f"{name}: {error}")
            with timed_stage(self.report, "Preparación general"):
                failures.extend(
                    refresh(
                        lambda area, message: self.report(f"{area}: {message}")
                    )
                )
            try:
                with timed_stage(self.report, "Control de Rentabilidad"):
                    call_command(
                        "prepare_profitability_control",
                        stdout=self.stdout,
                        stderr=self.stderr,
                    )
            except (CommandError, DashboardError, ValueError) as error:
                failures.append(f"Control de Rentabilidad: {error}")
            self.report(
                "Actualización: tiempo total "
                f"{perf_counter() - started:.1f} s; "
                f"{len(set(failures))} fallos de ejecución."
            )
            if failures:
                raise CommandError("\n".join(dict.fromkeys(failures)))
            self.stdout.write(
                "Actualización completa terminada; "
                "revisa los avisos de datos pendientes."
            )

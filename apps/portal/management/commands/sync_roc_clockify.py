"""Descarga explícita anual del grupo ROC."""

from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.portal.services.roc_clockify import sync_roc


class Command(BaseCommand):
    """Carga anual explícita y transaccional."""

    help = "Guarda Base Clockify ROC desde enero de 2026 hasta el corte."

    def add_arguments(self, parser):
        """Fecha máxima de los registros."""
        parser.add_argument("--hasta", default=timezone.localdate().isoformat())
        parser.add_argument(
            "--sin-preparar",
            action="store_true",
            help="Guarda ROC; sync_dashboard prepara una vez al final.",
        )

    def handle(self, *args, **options):
        """Descarga y publica un corte completo."""
        end = date.fromisoformat(options["hasta"])
        if end > timezone.localdate():
            raise CommandError("No se permite un corte futuro.")
        try:
            run = sync_roc(
                settings.CLOCKIFY_API_KEY,
                settings.CLOCKIFY_WORKSPACE_ID,
                end,
                self.stdout.write,
            )
        except ValueError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(
            f"Guardados: {run.entry_count}; "
            f"horas: {run.total_seconds / 3600:.2f}; corte: {run.end_date}"
        )
        if options["sin_preparar"]:
            return
        from apps.portal.services.prepared_refresh import refresh

        failures = refresh(
            lambda area, message: self.stdout.write(f"{area}: {message}")
        )
        if failures:
            raise CommandError(
                "El corte ROC quedó guardado, pero faltó preparar resultados: "
                + "; ".join(failures)
            )

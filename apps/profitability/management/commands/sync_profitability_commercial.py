"""Capture the available commercial extract independently of legacy reports."""

from django.core.management.base import BaseCommand, CommandError

from apps.profitability.commercial import NAME, capture
from apps.profitability.models import CommercialRow
from apps.profitability.sources import unavailable
from core.exceptions import DashboardError


class Command(BaseCommand):
    """This command reads the already synchronized local DataRevenue only."""

    help = "Guarda una revisión comercial de DataRevenue sólo en Rentabilidad."

    def handle(self, *args, **options):
        """Keep prior evidence and report an unavailable source explicitly."""
        try:
            source = capture()
        except DashboardError as error:
            unavailable(NAME, str(error))
            raise CommandError(str(error)) from error
        count = CommercialRow.objects.filter(
            observation__source=source, observation__revision=source.revision
        ).count()
        self.stdout.write(
            f"Referencia comercial: revisión {source.revision}, {count} filas; "
            "campos ausentes conservados pendientes."
        )

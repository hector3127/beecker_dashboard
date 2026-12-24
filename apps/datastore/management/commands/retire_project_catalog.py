"""Retire the remote catalog while preserving its historical classifications."""

from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.datastore.models import Client, Project, SheetSnapshot
from apps.portal.models import FinancialProjectCost
from apps.portal.services import financial_results
from apps.portal.services.executive_period import ExecutivePeriod, applied
from apps.portal.services.financial_sources import LocalSheets
from apps.portal.services.investment_accounts import investment_projects
from core.sheets.project_classification_archive import (
    ARCHIVE_NAME,
    RETIRED_NAMES,
)
from core.utils.text import normalize_name


class Command(BaseCommand):
    """Preserve classifications and repair only the requested current link."""
    help = (
        "Archive retired classifications and link FCM.000 from current sources."
    )

    def add_arguments(self, parser):
        """Opt into preparation of the single missing current project."""
        parser.add_argument("--prepare-current", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        """Archive once and resolve ownership from current evidence."""
        archive = SheetSnapshot.objects.filter(name=ARCHIVE_NAME).first()
        if archive is None:
            original = SheetSnapshot.objects.filter(
                name__in=RETIRED_NAMES
            ).first()
            if original is None:
                raise CommandError(
                    "Falta la copia local para preservar clasificaciones."
                )
            archive = SheetSnapshot.objects.create(
                name=ARCHIVE_NAME,
                rows=original.rows,
                row_count=original.row_count,
                synced_at=original.synced_at,
            )
        self.stdout.write(
            f"Clasificaciones archivadas: {archive.row_count} filas."
        )
        matches = investment_projects(LocalSheets()).get("fcm.000")
        if not matches or len(matches["accounts"]) != 1:
            raise CommandError(
                "FCM.000 no tiene una cuenta única en fuentes vigentes."
            )
        name = next(iter(matches["accounts"]))
        # Correct this one project without merging account names.
        if normalize_name(name) != normalize_name("Femsa Salud Ecuador"):
            raise CommandError(
                "La cuenta demostrada no coincide con Femsa Salud Ecuador."
            )
        client = Client.objects.get(key=normalize_name(name))
        project = Project.objects.get(internal_id="FCM.000")
        project.client = client
        project.sources = ["Clockify", "Proyectos", "DataRevenue"]
        project.save(update_fields=["client", "sources"])
        self.stdout.write(f"FCM.000 vinculado con {client.name}.")
        if options["prepare_current"]:
            self.prepare_current()

    def prepare_current(self):
        """Append the missing current project without republishing periods."""
        from apps.datastore.services.evidence_store import store_document
        from apps.portal.services.capacity_cutoff import source_date
        from apps.portal.services.revenue_costs import (
            calculate_project_cost,
            prepare_cost_context,
        )

        year = source_date().year
        with applied(
            ExecutivePeriod(date(year, 1, 1), date(year, 12, 31), "anio")
        ):
            prepared = financial_results.published()
            if prepared is None:
                self.stdout.write(
                    "Costo pendiente: no hay preparación del corte actual."
                )
                return
            if prepared.projects.filter(project_key="fcm.000").exists():
                self.stdout.write(
                    "Se conserva el costo/error de FCM.000 ya registrado."
                )
                return
            before = financial_results.identity()
            with financial_results.preparation_scope() as state:
                context = prepare_cost_context(LocalSheets())
                calculate_project_cost("FCM.000", context)
                result = state.costs.get("fcm.000")
            if not result or financial_results.identity() != before:
                raise CommandError(
                    "No se pudo preparar un costo coherente de FCM.000."
                )
            FinancialProjectCost.objects.create(
                preparation=prepared,
                project_key="fcm.000",
                project_id="FCM.000",
                result=store_document(result),
            )
            self.stdout.write(
                f"Costo actual añadido: {result.get('cost')} USD; "
                f"completo: {result.get('complete')}."
            )

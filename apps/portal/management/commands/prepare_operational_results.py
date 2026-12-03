"""Prepare operational projections from synchronized local sources."""

from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.portal.services import operational_results
from apps.portal.services.eva4_hours import resolve_month


class Command(BaseCommand):
    """Explicit preparation without downloads or approved monthly closes."""

    help = "Prepare Operations, capacity and EVA projections in the database."

    def add_arguments(self, parser):
        """Require explicit application and accept a month or Azure cut."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--month")
        parser.add_argument("--cut")
        parser.add_argument("--all-known", action="store_true")

    def handle(self, *args, **options):
        """Validate all parameters before preparing a coherent local cut."""
        if not operational_results.enabled():
            raise CommandError("OPERATIONAL_PREPARED_ENABLED must be enabled.")
        try:
            month = resolve_month(options["month"], timezone.localdate())
            cut = date.fromisoformat(options["cut"]) if options["cut"] else None
            if cut and cut > timezone.localdate():
                raise ValueError("El corte no puede estar en el futuro.")
            if options["all_known"] and (options["month"] or cut):
                raise ValueError("--all-known no admite --month ni --cut.")
        except ValueError as error:
            raise CommandError(str(error)) from error
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para preparar el corte."
            )
            return
        results = (
            operational_results.prepare_known_periods()
            if options["all_known"]
            else [
                operational_results.prepare(
                    month=month.strftime("%Y-%m"), cut=cut
                )
            ]
        )
        for result in results:
            self.stdout.write(str(result))

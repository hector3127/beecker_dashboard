"""Prepare persistent monthly ROC observations from local sources."""

from datetime import date

from django.core.management.base import BaseCommand, CommandError

from apps.portal.models import RocClockifyImport
from apps.portal.services.roc_prepared_hours import prepare_months


class Command(BaseCommand):
    """Explicit preparation; no external API calls or cache files."""

    help = "Prepare monthly ROC hours in the database after source import."

    def add_arguments(self, parser):
        """Select explicit publication or read-only inspection."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--month", help="Only this month (YYYY-MM).")
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        """Prepare local observations only when explicitly requested."""
        selected = None
        if options["month"]:
            try:
                selected = date.fromisoformat(options["month"] + "-01")
            except ValueError as error:
                raise CommandError("Use --month YYYY-MM.") from error
        run = RocClockifyImport.objects.order_by("-imported_at", "-pk").first()
        self.stdout.write(f"Latest ROC import: {run.pk if run else 'none'}")
        if not options["apply"]:
            self.stdout.write("Read only. Use --apply to prepare observations.")
            return
        count = prepare_months(selected, force=options["force"])
        self.stdout.write(self.style.SUCCESS(f"ROC months prepared: {count}"))

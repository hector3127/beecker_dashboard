"""Move the earlier import out of the legacy catalog with a backup."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.datastore.models import Client, ClientAlias, Project, SheetSnapshot
from apps.datastore.services.catalogs import CatalogResult, build_clients
from apps.profitability.models import Account, SourceSnapshot
from apps.profitability.sources import save_source
from core.data_cache import read_revision


class Command(BaseCommand):
    """Restore source ownership without replacing legacy project identities."""

    help = "Separa la importación previa de Clientes del catálogo original."

    def add_arguments(self, parser):
        """Require an explicit application after the read-only preview."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Back up the exact affected rows and atomically restore ownership."""
        source = SheetSnapshot.objects.filter(name="Clientes").first()
        if source is None:
            self.stdout.write(
                f"Sin importación compartida. Rentabilidad: "
                f"{Account.objects.filter(active=True).count()} clientes."
            )
            return
        if not options["apply"]:
            self.stdout.write(
                f"Clientes: {source.row_count - 1} filas para separar. "
                "Usa --apply para guardar respaldo y aplicar."
            )
            return
        with transaction.atomic():
            revision = read_revision()
            clients = list(Client.objects.values())
            aliases = list(ClientAlias.objects.values())
            projects = dict(
                Project.objects.values_list("internal_id", "client_id")
            )
            stamp = timezone.now().strftime("%Y%m%dT%H%M%S%fZ")
            backup = (
                Path("tmp/backups") / f"profitability-isolation-{stamp}.json"
            )
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_text(
                json.dumps(
                    {
                        "clients": clients,
                        "aliases": aliases,
                        "project_clients": projects,
                        "source": source.rows,
                        "profitability_sources": list(
                            SourceSnapshot.objects.values()
                        ),
                        "profitability_accounts": list(
                            Account.objects.values()
                        ),
                    },
                    ensure_ascii=False,
                    default=str,
                ),
                encoding="utf-8",
            )
            save_source("Clientes", source.rows)
            sheets = dict(SheetSnapshot.objects.values_list("name", "rows"))
            sheets.pop("Clientes", None)
            result = CatalogResult()
            build_clients(sheets, result)
            if result.warnings:
                raise CommandError("; ".join(result.warnings))
            if projects != dict(
                Project.objects.values_list("internal_id", "client_id")
            ):
                raise CommandError("Aislamiento cancelado: cambió un vínculo.")
            for alias in aliases:
                if (
                    alias["manual"]
                    and not ClientAlias.objects.filter(
                        key=alias["key"],
                        client_id=alias["client_id"],
                        manual=True,
                    ).exists()
                ):
                    raise CommandError(
                        "Aislamiento cancelado: cambió un alias."
                    )
            source.delete()
            if revision != read_revision():
                raise CommandError("Aislamiento cancelado: cambió la revisión.")
        self.stdout.write(
            f"Rentabilidad: {Account.objects.filter(active=True).count()} "
            f"clientes propios. Catálogo original: {Client.objects.count()}. "
            f"Vínculos conservados: {len(projects)}. Respaldo: {backup}"
        )

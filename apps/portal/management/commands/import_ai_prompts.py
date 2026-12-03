"""Explicit one-time migration of existing custom RAID prompts."""

from typing import Any

from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandParser

from apps.daily.services.claude_assist import RAID_PROMPT_KEYS, RISK_PROMPT_KEY
from apps.portal.services.service_results import DatabaseResults


class Command(BaseCommand):
    """Copy known permanent prompts without enumerating other cache data."""

    help = (
        "Migra los prompts personalizados de IA a la base sin sobrescribirlos."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        """No persisted changes without explicit application."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        """Do not print prompt content or touch the previous backend values."""
        store = DatabaseResults("project_ai")
        marker = "__legacy_prompts_imported__"
        if store.get(marker):
            self.stdout.write("Prompts ya revisados; no se sobrescribieron.")
            return
        if not options["apply"]:
            self.stdout.write(
                "Sólo lectura. Usa --apply para migrar los prompts."
            )
            return
        copied = 0
        for key in (RISK_PROMPT_KEY, *RAID_PROMPT_KEYS.values()):
            value = cache.get(key)
            if isinstance(value, str):
                copied += store.import_prompt(key, value)
        store.set(marker, True, None)
        self.stdout.write(f"Prompts conservados en base: {copied}.")

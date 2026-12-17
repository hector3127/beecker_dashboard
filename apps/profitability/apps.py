"""Register the module without connecting signals to legacy data."""

from django.apps import AppConfig


class ProfitabilityConfig(AppConfig):
    """Own tables and jobs for the new profitability module."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.profitability"

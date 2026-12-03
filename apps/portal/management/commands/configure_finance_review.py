"""Prepare Finance capabilities without assigning people or enforcing access."""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Create the explicit capabilities for Finance's review workspace."""

    help = "Prepara el grupo Finanzas; no asigna usuarios ni activa accesos."

    def handle(self, *args, **options):
        """Keep all existing group permissions and add only this workspace."""
        group, _ = Group.objects.get_or_create(name="Finanzas")
        permissions = Permission.objects.filter(
            content_type__app_label="access",
            codename__in={"view_costs", "view_executive", "review_finance"},
        )
        group.permissions.add(*permissions)
        self.stdout.write(
            f"Finanzas: {permissions.count()} permisos preparados. "
            "Sin usuarios asignados; ACCESS_ENFORCED no se modifica."
        )

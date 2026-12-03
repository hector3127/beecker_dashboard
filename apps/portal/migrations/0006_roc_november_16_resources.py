"""Capacidad ROC de noviembre confirmada por Héctor el 26/11/2026."""

from datetime import date

from django.db import migrations
from django.utils import timezone


def confirm_november_resources(apps, schema_editor):
    """Actualiza el mes autorizado conservando su calendario y jornada."""
    model = apps.get_model("portal", "RocMonthlyCapacity")
    plans = model.objects.using(schema_editor.connection.alias)
    plan = plans.filter(month=date(2026, 11, 1)).first()
    if plan is not None:
        plans.filter(pk=plan.pk).update(
            resources=16,
            capacity_hours=16 * plan.working_days * plan.hours_per_day,
            source="Confirmado por Héctor · 26/11/2026 · 16 recursos",
            updated_at=timezone.now(),
        )


class Migration(migrations.Migration):
    dependencies = [("portal", "0005_roc_monthly_capacity")]

    operations = [
        migrations.RunPython(
            confirm_november_resources, migrations.RunPython.noop
        )
    ]

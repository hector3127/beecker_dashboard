"""Referencias enero/mayo del GSE ROC compartido el 26/11/2026."""

from datetime import date

from django.db import migrations
from django.utils import timezone


def update_reference(apps, schema_editor):
    """Conserva noviembre confirmado y cualquier ajuste posterior ajeno."""
    plans = apps.get_model("portal", "RocMonthlyCapacity").objects.using(
        schema_editor.connection.alias
    )
    for month, old_people, old_hours, people, hours in (
        (1, 15, 2640, 15, 2560),
        (5, 15, 2520, 16, 2688),
    ):
        plans.filter(
            month=date(2026, month, 1),
            resources=old_people,
            capacity_hours=old_hours,
        ).update(
            resources=people,
            capacity_hours=hours,
            source=(
                "GSE_ROC_01 compartido por Héctor · 26/11/2026"
                + (" · ajuste explícito enero −80 h" if month == 1 else "")
            ),
            updated_at=timezone.now(),
        )


class Migration(migrations.Migration):
    dependencies = [("portal", "0006_roc_november_16_resources")]
    operations = [
        migrations.RunPython(update_reference, migrations.RunPython.noop)
    ]

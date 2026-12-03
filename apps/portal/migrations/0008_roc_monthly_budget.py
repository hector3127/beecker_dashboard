from datetime import date

from django.db import migrations, models


def seed(apps, schema_editor):
    plan = apps.get_model("portal", "RocMonthlyBudget")
    values = {
        "SaaS": [491, 541, 561, 661, 716, 696, 696, 736, 791, 791, 791, 791],
        "AER ROC": [176, 160, 176, 176, 168, 176, 184, 168, 176, 88, 84, 92],
        "ROC": [969, 985, 969, 969, 977, 969, 961, 1145, 1137, 978, 986, 970],
        "RaaS": [488, 514, 514, 514, 532, 582, 569, 569, 643, 633, 721, 721],
    }
    totals = [
        2124,
        2200,
        2220,
        2320,
        2393,
        2423,
        2410,
        2618,
        2747,
        2578,
        2666,
        2666,
    ]
    for i, total in enumerate(totals):
        services = {k: v[i] for k, v in values.items()}
        plan.objects.using(schema_editor.connection.alias).get_or_create(
            month=date(2026, i + 1, 1),
            defaults={
                "total_hours": total,
                "services": services,
                "source": "Presupuesto ROC confirmado por Héctor · 27/11/2026",
            },
        )


class Migration(migrations.Migration):
    dependencies = [("portal", "0007_roc_capacity_reference_2026")]
    operations = [
        migrations.CreateModel(
            name="RocMonthlyBudget",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("month", models.DateField(unique=True)),
                ("total_hours", models.PositiveIntegerField()),
                ("services", models.JSONField(default=dict)),
                ("source", models.CharField(max_length=250)),
            ],
        ),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]

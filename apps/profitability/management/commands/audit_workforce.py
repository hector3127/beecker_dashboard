"""Export a local HR migration audit without changing business data."""

import csv
import json
from datetime import date
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.portal.services.capacity_cutoff import source_date
from apps.profitability.workforce import START
from apps.profitability.workforce_audit import audit_workforce


def safe_cell(value):
    """Keep text from being interpreted as an Excel formula."""
    text = str(value if value is not None else "")
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def export_report(result, folder):
    """Write reviewable evidence without copying source workbooks."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "auditoria.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    people = {p["user_id"]: p for p in result["people"]}
    with (folder / "personas.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "ID Clockify",
                "Nombres Clockify",
                "Nombre Planilla",
                "Vínculo",
                "Puesto actual",
                "Rol de referencia Bandas/rol",
                "Banda actual",
                "Primera fecha",
                "Última fecha",
                "Horas registradas",
                "Incidencias RH",
            ]
        )
        for person in result["people"]:
            current = person["current_reference"]
            writer.writerow(
                map(
                    safe_cell,
                    [
                        person["user_id"],
                        " / ".join(person["clockify_names"]),
                        person["hr_name"],
                        person["identity"],
                        current.get("job", ""),
                        " / ".join(person.get("legacy_role_reference", [])),
                        current.get("band", ""),
                        person["first"],
                        person["last"],
                        round(person["seconds"] / 3600, 4),
                        "; ".join(person["hr_issues"]),
                    ],
                )
            )
    with (folder / "pendientes.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "ID Clockify",
                "Nombres Clockify",
                "Nombre Planilla",
                "Mes",
                "Motivo",
                "Horas afectadas",
                "Registros",
                "Primera fecha",
                "Última fecha",
                "Evidencia de bandas y origen",
            ]
        )
        for item in result["exceptions"]:
            person = people.get(item["user_id"], {})
            writer.writerow(
                map(
                    safe_cell,
                    [
                        item["user_id"],
                        " / ".join(person.get("clockify_names", [])),
                        person.get("hr_name", ""),
                        item["month"],
                        item["reason"],
                        round(item["seconds"] / 3600, 4),
                        item["entries"],
                        item["days"][0],
                        item["days"][-1],
                        json.dumps(item["evidence"], ensure_ascii=False),
                    ],
                )
            )
    summary = result["summary"]
    lines = [
        "# Cobertura de Planilla Máster",
        "",
        f"Periodo: {result['from']} a {result['until']}.",
        f"Planilla: revisión {result['hr_revision']}, "
        f"observada {result['hr_synced_at']}.",
        "",
        "Personas Clockify con horas: "
        f"**{summary['clockify_users_with_hours']}**.",
        f"Registros positivos revisados: **{summary['entries']}**.",
        "",
        "## Vínculos de las personas con horas",
        "",
        "| Estado | Personas |",
        "| --- | ---: |",
        *[
            f"| {reason} | {count} |"
            for reason, count in summary["identity_coverage"].items()
        ],
        "",
        "Personas de Planilla sin horas en este periodo: "
        f"{summary['hr_without_hours']}.",
        "",
        "## Excepciones",
        "",
        "| Motivo | Casos persona/mes |",
        "| --- | ---: |",
        *[
            f"| {reason} | {count} |"
            for reason, count in summary["exceptions_by_reason"].items()
        ],
        "",
        "Los motivos pueden superponerse; "
        "no se suman como personas u horas únicas.",
        "Un puesto actual no acredita el puesto de meses anteriores. "
        "Una banda sin tarifa puede estar documentada: "
        "esta auditoría separa banda de costo.",
        "Las diferencias con Bandas/rol requieren revisión; "
        "no implican que una fuente sea automáticamente correcta.",
        "Las personas sin horas no se cuentan "
        "como registros de consumo sin cobertura.",
        "El desglose por persona/mes y las fechas están en pendientes.csv; "
        "las personas de RH sin horas y los conflictos estructurales "
        "están en auditoria.json.",
    ]
    labels = {
        "identity_missing": "Sin vínculo con Planilla",
        "identity_ambiguous": "Identidad ambigua",
        "missing_user_id": "Registro sin ID de usuario",
        "historical_job_pending": "Puesto histórico sin acreditar",
        "historical_band_pending": "Banda histórica sin acreditar",
        "employment_period_pending": "Horas sin vigencia laboral única",
        "legacy_band_difference": "Banda distinta frente a Bandas/rol",
    }
    lines += [
        "",
        "## Personas afectadas por cada motivo",
        "",
        "| Motivo | Personas |",
        "| --- | ---: |",
    ]
    for reason, count in summary["affected_users_by_reason"].items():
        lines.append(f"| {labels.get(reason, reason)} | {count} |")
    lines += [
        "",
        "## Identidades por revisar",
        "",
        "| Nombre en Clockify | Horas registradas |",
        "| --- | ---: |",
    ]
    for person in result["people"]:
        if person["identity"] != "matched":
            names = " / ".join(person["clockify_names"]).replace("|", " ")
            lines.append(f"| {names} | {round(person['seconds'] / 3600):,} |")
    lines += [
        "",
        "Una cuenta genérica requiere confirmar su uso; "
        "no se excluye automáticamente de las horas.",
        "Registros de duración cero excluidos de la población con horas: "
        f"{summary['zero_duration_entries']}.",
        "La fecha de consulta no certifica una descarga remota nueva "
        "de cada mes; sus observaciones se conservan en auditoria.json.",
    ]
    (folder / "resumen.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


class Command(BaseCommand):
    """Read imported HR and Clockify only; no synchronization or publication."""

    help = "Audita cobertura de Planilla Máster y Clockify desde 2026."

    def add_arguments(self, parser):
        """Accept a date and an optional local evidence directory."""
        parser.add_argument("--hasta", default="")
        parser.add_argument("--salida", default="")

    def handle(self, *args, **options):
        """Print counts and optionally export the diagnostic evidence."""
        try:
            until = (
                date.fromisoformat(options["hasta"])
                if options["hasta"]
                else source_date()
            )
            if until < START or until > source_date():
                raise ValueError(
                    "El corte debe estar entre 2026 "
                    "y la fecha disponible de la base."
                )
            result = audit_workforce(until)
        except ValueError as error:
            raise CommandError(str(error)) from error
        if options["salida"]:
            export_report(result, Path(options["salida"]).resolve())
        self.stdout.write(json.dumps(result["summary"], ensure_ascii=False))

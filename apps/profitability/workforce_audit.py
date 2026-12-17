"""Read-only migration coverage; no source updates or report publication."""

from collections import Counter, defaultdict
from datetime import date

from django.db.models import Count, Sum

from apps.datastore.models import (
    ClockifyMonthSync,
    ClockifyTimeEntry,
    SheetSnapshot,
)
from apps.profitability.models import WorkforcePerson
from apps.profitability.workforce import START, key, workforce_summary
from apps.profitability.workforce_directory import WorkforceDirectory
from core.data_cache import read_revision

MONTHS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def audit_workforce(until: date):
    """Audit only synchronized hours and HR, preserving exact denominators."""
    revision = read_revision()
    directory = WorkforceDirectory()
    source = directory.source
    if source is None:
        raise ValueError("Falta importar Planilla Máster.")
    source_identity = (source.revision, source.fingerprint, source.synced_at)
    legacy = SheetSnapshot.objects.filter(name="Bandas/rol").first()
    legacy_people = defaultdict(list)
    if legacy and legacy.rows:
        headers = [key(h) for h in legacy.rows[0]]
        for row in legacy.rows[1:]:
            item = dict(zip(headers, row, strict=False))
            if key(item.get("nombre")):
                legacy_people[key(item["nombre"])].append(item)
    groups = (
        ClockifyTimeEntry.objects.filter(
            entry_date__gte=START,
            entry_date__lte=until,
            duration_seconds__gt=0,
        )
        .values("user_id", "user_name", "entry_date")
        .annotate(seconds=Sum("duration_seconds"), entries=Count("entry_id"))
        .order_by("user_id", "entry_date")
    )
    people = {}
    months = defaultdict(lambda: {"seconds": 0, "entries": 0})
    issues = defaultdict(
        lambda: {"seconds": 0, "entries": 0, "days": set(), "evidence": []}
    )
    totals = Counter()
    for group in groups.iterator():
        uid, name, day = (
            group["user_id"],
            group["user_name"],
            group["entry_date"],
        )
        seconds, entries = group["seconds"], group["entries"]
        totals["seconds"] += seconds
        totals["entries"] += entries
        if not uid:
            identity = "missing_user_id"
        else:
            identity = (
                "matched"
                if directory.person(uid)
                else directory.identity_reason(uid)
            )
        person = directory.person(uid)
        profile = people.setdefault(
            uid or "@missing-id",
            {
                "user_id": uid,
                "clockify_names": set(),
                "identity": identity,
                "hr_name": person.name if person else "",
                "seconds": 0,
                "entries": 0,
                "first": day.isoformat(),
                "last": day.isoformat(),
                "current_reference": directory.current(uid) if person else {},
                "hr_issues": person.issues if person else [],
            },
        )
        profile["clockify_names"].add(name)
        profile["seconds"] += seconds
        profile["entries"] += entries
        profile["last"] = day.isoformat()
        result = (
            directory.at(uid, day)
            if identity == "matched"
            else {"reason": identity}
        )
        reasons = (
            [result["reason"]]
            if result["reason"]
            else [result["job_reason"], result["band_reason"]]
        )
        old = legacy_people.get(key(person.name if person else name), [])
        profile["legacy_role_reference"] = sorted(
            {str(item.get("rol", "")) for item in old if item.get("rol")}
        )
        legacy_band = (
            old[0].get(MONTHS[day.month - 1], "") if len(old) == 1 else ""
        )
        if len(old) > 1:
            reasons.append("legacy_name_ambiguous")
        if (
            result.get("band")
            and legacy_band
            and key(result["band"]) != key(legacy_band)
        ):
            reasons.append("legacy_band_difference")
        bucket = months[(uid, day.strftime("%Y-%m"))]
        bucket["seconds"] += seconds
        bucket["entries"] += entries
        for reason in set(filter(None, reasons)):
            issue = issues[(uid, day.strftime("%Y-%m"), reason)]
            issue["seconds"] += seconds
            issue["entries"] += entries
            issue["days"].add(day.isoformat())
            evidence = {
                "hr_band": result.get("band", ""),
                "legacy_band": str(legacy_band),
                "band_source_sheet": result.get("band_source_sheet", ""),
                "band_source_row": result.get("band_source_row"),
                "period_count": result.get("period_count"),
            }
            if evidence not in issue["evidence"]:
                issue["evidence"].append(evidence)
    hr_people = list(
        WorkforcePerson.objects.filter(
            source=source, present=True
        ).prefetch_related("periods", "changes")
    )
    with_hours = {uid for uid in people if uid != "@missing-id"}
    coverage = Counter(p["identity"] for p in people.values() if p["user_id"])
    exceptions = [
        {
            "user_id": uid,
            "month": month,
            "reason": reason,
            "seconds": row["seconds"],
            "entries": row["entries"],
            "days": sorted(row["days"]),
            "evidence": row["evidence"],
        }
        for (uid, month, reason), row in sorted(issues.items())
    ]
    for person in people.values():
        person["clockify_names"] = sorted(person["clockify_names"])
    structural = []
    reentries = []
    ids = defaultdict(list)
    for person in hr_people:
        if person.clockify_user_id:
            ids[person.clockify_user_id].append(person.name)
        periods = sorted(
            [p for p in person.periods.all() if p.present],
            key=lambda p: p.start,
        )
        if len(periods) > 1:
            reentries.append({"name": person.name, "periods": len(periods)})
        for index, first in enumerate(periods):
            for second in periods[index + 1 :]:
                if max(first.start, second.start, START) <= min(
                    first.end or date.max, second.end or date.max, until
                ):
                    structural.append(
                        {
                            "name": person.name,
                            "reason": "overlapping_employment_periods",
                            "origins": [
                                [p.source_sheet, p.source_row]
                                for p in [first, second]
                            ],
                        }
                    )
        if person.issues:
            structural.append(
                {
                    "name": person.name,
                    "reason": "hr_import_issues",
                    "issues": person.issues,
                }
            )
    for uid, names in ids.items():
        if len(names) > 1:
            structural.append(
                {
                    "user_id": uid,
                    "reason": "duplicate_hr_clockify_id",
                    "names": names,
                }
            )
    names_to_ids = defaultdict(set)
    for uid, person in people.items():
        for name in person["clockify_names"]:
            names_to_ids[key(name)].add(uid)
    for name, uids in names_to_ids.items():
        if len(uids) > 1:
            structural.append(
                {
                    "name": name,
                    "reason": "clockify_name_collision",
                    "user_ids": sorted(uids),
                }
            )
    result = {
        "from": START.isoformat(),
        "until": until.isoformat(),
        "source_revision": revision,
        "hr_revision": source.revision,
        "hr_synced_at": source.synced_at.isoformat(),
        "hr_error": source.error,
        "legacy_synced_at": legacy.synced_at.isoformat() if legacy else None,
        "summary": {
            **totals,
            "zero_duration_entries": ClockifyTimeEntry.objects.filter(
                entry_date__gte=START,
                entry_date__lte=until,
                duration_seconds=0,
            ).count(),
            "undated_entries": ClockifyTimeEntry.objects.filter(
                month__gte=START,
                month__lte=until.replace(day=1),
                entry_date__isnull=True,
            ).aggregate(
                entries=Count("entry_id"), seconds=Sum("duration_seconds")
            ),
            "clockify_users_with_hours": len(with_hours),
            "entries_without_user_id": people.get("@missing-id", {}).get(
                "entries", 0
            ),
            "identity_coverage": dict(coverage),
            "hr": workforce_summary(source),
            "hr_without_hours": sum(
                p.clockify_user_id not in with_hours for p in hr_people
            ),
            "exceptions_by_reason": dict(
                Counter(r["reason"] for r in exceptions)
            ),
            "affected_users_by_reason": {
                reason: len(
                    {
                        r["user_id"]
                        for r in exceptions
                        if r["reason"] == reason and r["user_id"]
                    }
                )
                for reason in sorted({r["reason"] for r in exceptions})
            },
            "structural_issues": len(structural),
            "people_with_multiple_employment_periods": len(reentries),
        },
        "people": list(people.values()),
        "clockify_month_observations": list(
            ClockifyMonthSync.objects.filter(month__gte=START, month__lte=until)
            .order_by("month")
            .values("month", "synced_at", "entries_count")
        ),
        "months": [
            {"user_id": uid, "month": month, **value}
            for (uid, month), value in sorted(months.items())
        ],
        "exceptions": exceptions,
        "structural_issues": structural,
        "people_with_multiple_employment_periods": reentries,
        "hr_without_hours": [
            {"name": p.name, "link_status": p.link_status, "issues": p.issues}
            for p in hr_people
            if p.clockify_user_id not in with_hours
        ],
    }
    source.refresh_from_db()
    if read_revision() != revision or source_identity != (
        source.revision,
        source.fingerprint,
        source.synced_at,
    ):
        raise ValueError(
            "Las fuentes cambiaron durante la auditoría; repite la consulta."
        )
    return result

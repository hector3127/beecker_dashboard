"""Personnel reference data kept separate from project costing and roles."""

from collections import defaultdict

from django.conf import settings

from apps.datastore.models import ClockifyTimeEntry
from apps.profitability.models import SourceSnapshot
from apps.profitability.workforce import key
from apps.profitability.workforce_directory import WorkforceDirectory


def enrich_workforce_reference(rows, entries, *, name_field="nombre"):
    """Annotate only selected resources using unique imported HR identities."""
    if not settings.PLANILLA_MASTER_SPREADSHEET_ID:
        return None
    directory = WorkforceDirectory()
    if directory.source is None:
        return None
    source = directory.source
    original = (
        source.revision,
        source.fingerprint,
        source.synced_at,
        source.error,
    )
    entries_by_name = defaultdict(list)
    for entry in entries:
        entries_by_name[key(entry.resource_name)].append(entry)
    entry_ids = list({e.entry_id for e in entries if e.entry_id})
    entry_users = {}
    for offset in range(0, len(entry_ids), 1000):
        entry_users.update(
            ClockifyTimeEntry.objects.filter(
                entry_id__in=entry_ids[offset : offset + 1000]
            ).values_list("entry_id", "user_id")
        )
    hr_names = defaultdict(set)
    for uid, people in directory.resolver.people.items():
        for person in people:
            hr_names[key(person.name)].add(uid)
    for row in rows:
        selected = entries_by_name.get(key(row[name_field]), [])
        identities = {entry_users.get(e.entry_id, "") for e in selected}
        if not selected:
            identities = hr_names.get(key(row[name_field]), set())
        if len(identities) != 1 or "" in identities:
            row["planilla"] = {"reason": "identity_pending"}
            continue
        uid = next(iter(identities))
        current = directory.current(uid)
        if not current.get("reason"):
            reference = {
                **current,
                "kind": "current",
                "date": current["observed_on"],
            }
            person = directory.person(uid)
            if "current_band_history_mismatch" in person.issues:
                reference.update(band="", band_reason="band_history_conflict")
        else:
            dates = [e.entry_date.date() for e in selected if e.entry_date]
            if dates:
                day = max(dates)
                reference = {
                    **directory.at(uid, day),
                    "kind": "historical",
                    "date": day.isoformat(),
                }
            else:
                reference = current
        row["planilla"] = {
            **reference,
            "source": "Planilla Máster",
            "revision": source.revision,
            "update_pending": bool(source.error),
        }
    latest = SourceSnapshot.objects.filter(pk=source.pk).first()
    if latest is None or original != (
        latest.revision,
        latest.fingerprint,
        latest.synced_at,
        latest.error,
    ):
        for row in rows:
            row["planilla"] = {"reason": "source_changed"}
    return {
        "source": "Planilla Máster",
        "revision": source.revision,
        "synced_at": source.synced_at.isoformat(),
        "update_pending": bool(source.error),
    }

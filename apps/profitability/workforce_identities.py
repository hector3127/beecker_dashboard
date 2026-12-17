"""Durable local Clockify identity evidence; HR workbooks stay read only."""

import hashlib
import json
from collections import defaultdict

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.datastore.models import PersonAlias
from apps.gse.exceptions import GseError
from apps.profitability.models import SourceSnapshot, WorkforcePerson


def evidence_name():
    """Keep observations scoped to the configured HR workbook."""
    return "Clockify identities:" + settings.PLANILLA_MASTER_SPREADSHEET_ID


def evidence_candidates():
    """No network or worksheet operations are needed to reuse observations."""
    if not settings.PLANILLA_MASTER_SPREADSHEET_ID:
        return []
    snapshot = SourceSnapshot.objects.filter(pk=evidence_name()).first()
    return snapshot.rows if snapshot else []


def require_workforce():
    """Reject the retired writer even on installations without imported HR."""
    from apps.profitability.workforce import source_name

    source = (
        SourceSnapshot.objects.filter(
            pk=source_name(settings.PLANILLA_MASTER_SPREADSHEET_ID)
        ).first()
        if settings.PLANILLA_MASTER_SPREADSHEET_ID
        else None
    )
    if source is None or not source.rows or source.error:
        raise GseError("Configura e importa Planilla Máster para vincular IDs.")
    if not WorkforcePerson.objects.filter(source=source, present=True).exists():
        raise GseError("Planilla Máster no tiene personas importadas.")
    return source


@transaction.atomic
def save_workforce_ids(candidates, expected=None):
    """Update links and a separate evidence snapshot, never HR observations."""
    from apps.profitability.workforce import (
        clockify_candidates,
        key,
        workforce_fingerprint,
    )

    source = require_workforce()
    source = SourceSnapshot.objects.select_for_update().get(pk=source.pk)
    if (
        expected
        and (source.pk, source.revision, source.fingerprint, source.synced_at)
        != expected
    ):
        raise GseError("Planilla Máster cambió durante la búsqueda; reintenta.")
    people = list(
        WorkforcePerson.objects.select_for_update().filter(
            source=source,
            present=True,
        )
    )
    if source.error or not source.rows or not people:
        raise GseError("Planilla Máster no tiene una importación válida.")
    observations = {
        (str(name).strip(), str(uid).strip())
        for name, uid in [*evidence_candidates(), *candidates]
        if key(name) and uid and str(uid).strip()
    }
    for person in people:
        for uid in [*person.candidates, person.clockify_user_id]:
            if uid:
                observations.add((person.name, uid))
    by_uid = defaultdict(list)
    for person in people:
        if person.clockify_user_id and person.link_status == "matched":
            by_uid[person.clockify_user_id].append(person)
    aliases = {}
    for alias, uid in PersonAlias.objects.exclude(
        person__clockify_user_id=""
    ).values_list("key", "person__clockify_user_id"):
        owners = by_uid.get(uid, [])
        if len(owners) == 1:
            aliases[key(alias)] = owners[0].name
    for name, uid in list(observations):
        if key(name) in aliases:
            observations.add((aliases[key(name)], uid))
    rows = [list(pair) for pair in sorted(observations)]
    digest = hashlib.sha256(
        json.dumps(rows, ensure_ascii=False).encode()
    ).hexdigest()
    evidence = (
        SourceSnapshot.objects.select_for_update()
        .filter(pk=evidence_name())
        .first()
    )
    if evidence is None or evidence.fingerprint != digest:
        SourceSnapshot.objects.update_or_create(
            name=evidence_name(),
            defaults={
                "rows": rows,
                "fingerprint": digest,
                "revision": evidence.revision + 1 if evidence else 1,
                "synced_at": timezone.now(),
                "error": "",
            },
        )
    matches = clockify_candidates()
    for person in people:
        matches[person.key].update(person.candidates)
        if person.clockify_user_id:
            matches[person.key].add(person.clockify_user_id)
    reverse = defaultdict(set)
    for person in people:
        for uid in matches[person.key]:
            reverse[uid].add(person.key)
    saved, pending, changed = 0, [], False
    for person in people:
        ids = sorted(matches[person.key])
        ambiguous = len(ids) > 1 or any(len(reverse[uid]) > 1 for uid in ids)
        status = "ambiguous" if ambiguous else "matched" if ids else "unmatched"
        uid = ids[0] if status == "matched" else person.clockify_user_id
        if status != "matched":
            pending.append(person.name)
        if (uid, status, ids) != (
            person.clockify_user_id,
            person.link_status,
            person.candidates,
        ):
            saved += int(status == "matched" and uid != person.clockify_user_id)
            person.clockify_user_id, person.link_status, person.candidates = (
                uid,
                status,
                ids,
            )
            person.save(
                update_fields=["clockify_user_id", "link_status", "candidates"]
            )
            changed = True
    if changed:
        source.revision += 1
        source.fingerprint = workforce_fingerprint(
            source.rows, matches, [p.key for p in people]
        )
        # Keep the observation date of the actual HR read.
        source.save(update_fields=["revision", "fingerprint"])
    return {
        "ok": True,
        "guardados": saved,
        "pendientes": sorted(pending),
        "destino": "Planilla Máster · vínculos locales",
        "revision": source.revision,
    }

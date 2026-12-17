"""Personnel and provider identities from the imported HR directory."""

from collections import Counter, defaultdict

from django.conf import settings
from django.db.models import Q

from apps.datastore.models import ClockifyTimeEntry
from apps.profitability.models import SourceSnapshot, WorkforcePerson
from apps.profitability.workforce import START, source_name
from core.exceptions import DashboardError


def person_inputs(columns, sheets, result, users):
    """Keep operational aliases, but never elect an ID by row order."""
    from apps.datastore.services.catalogs import (
        clean_text,
        collect_names,
        name_key,
        read_column,
    )

    source = (
        SourceSnapshot.objects.select_for_update()
        .filter(pk=source_name(settings.PLANILLA_MASTER_SPREADSHEET_ID))
        .first()
    )
    if source is None or not source.rows or source.error:
        raise DashboardError(
            "Planilla Máster no disponible para actualizar el catálogo; "
            "se conserva el catálogo anterior."
        )
    columns = [
        c for c in columns if c[0] not in {"Bandas/rol", "Banda salarial"}
    ]
    grouped = collect_names(
        [(s, i, h) for s, i, h, _ in columns], sheets, result.warnings
    )
    roles = defaultdict(set)
    for sheet, index, header, role in columns:
        for value in (
            read_column(sheets.get(sheet, []), index, header, sheet, []) or []
        ):
            if name_key(value):
                roles[name_key(value)].add(role)
    people = list(WorkforcePerson.objects.filter(source=source, present=True))
    if not people:
        raise DashboardError(
            "Planilla Máster sin personas importadas; "
            "se conserva el catálogo anterior."
        )
    hr_by_name = defaultdict(list)
    hr_by_id = defaultdict(list)
    candidates = defaultdict(set)
    for person in people:
        key = name_key(person.name)
        hr_by_name[key].append(person)
        grouped.setdefault(key, Counter())[person.name] += 1
        roles[key].add("recurso")
        if person.link_status == "matched" and person.clockify_user_id:
            hr_by_id[person.clockify_user_id].append(person)
            candidates[key].add(person.clockify_user_id)
    for uid, name in users:
        key = name_key(name)
        if key:
            grouped.setdefault(key, Counter())[clean_text(name)] += 1
            roles[key].add("usuario_clockify")
            candidates[key].add(uid)

    # A confirmed HR link can coexist with an earlier Clockify account.
    # Never discard a conflicting ID with activity in the migrated period.
    active_ids = set(
        ClockifyTimeEntry.objects.filter(
            Q(entry_date__gte=START)
            | Q(entry_date__isnull=True, month__gte=START)
        )
        .exclude(user_id="")
        .values_list("user_id", flat=True)
        .distinct()
    )
    for key, hr in hr_by_name.items():
        if len(hr) != 1 or hr[0].link_status != "matched":
            continue
        uid = hr[0].clockify_user_id
        if uid and len(hr_by_id[uid]) == 1:
            historical = candidates[key] - {uid}
            if historical and historical.isdisjoint(active_ids):
                candidates[key] = {uid}

    identities, canonical, preferred = {}, {}, {}
    for key, ids in candidates.items():
        hr = hr_by_name.get(key, [])
        if (
            len(ids) != 1
            or len(hr) > 1
            or (hr and hr[0].link_status != "matched")
        ):
            result.warnings.append(
                f"{key}: identidad Clockify pendiente de revisión."
            )
            continue
        uid = next(iter(ids))
        owners = hr_by_id.get(uid, [])
        if len(owners) > 1 or (
            owners and candidates[name_key(owners[0].name)] != {uid}
        ):
            result.warnings.append(
                f"{key}: ID Clockify duplicado en Planilla Máster."
            )
            continue
        identities[key] = uid
        if owners:
            canonical[key] = name_key(owners[0].name)
    for key, owners in hr_by_name.items():
        if len(owners) == 1:
            preferred[key] = owners[0].name
    return grouped, roles, identities, canonical, preferred

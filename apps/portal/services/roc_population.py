"""Exclusión de residentes sin reconstruir la capacidad mensual confirmada."""

from collections import defaultdict

from django.db.models import Q

from apps.datastore.models import SheetSnapshot
from apps.gse.services.cells import norm
from apps.gse.services.roster import find_band_column
from core.utils.text import normalize_name

# Personas identificadas como residentes en el detalle compartido por Héctor.
CONFIRMED_RESIDENTS = frozenset(
    normalize_name(name)
    for name in (
        "Cesar Meza Hernandez",
        "Mariel Trejo Garcia",
        "Martin Gervacio Rodriguez Vaquero",
        "Rosa Salas Torres",
        "Samuel Nuñez Elizalde",
        "Samuel Villanueva Aguero",
    )
)


def without_residents(rows):
    """Conserva las fuentes; la exclusión sólo afecta la consulta."""
    flags = {}
    sheet = SheetSnapshot.objects.filter(name="Bandas/rol").first()
    if sheet and sheet.rows:
        headers = [norm(value) for value in sheet.rows[0]]
        id_col = next(
            (i for i, h in enumerate(headers) if h == "id clockify"), -1
        )
        for row in sheet.rows[1:]:
            if not row or not str(row[0]).strip():
                continue
            name = normalize_name(str(row[0]))
            uid = str(row[id_col]).strip() if 0 <= id_col < len(row) else ""
            resident = False
            for month in range(1, 13):
                col = find_band_column(headers, month, "2026")
                value = norm(row[col]) if 0 <= col < len(row) else ""
                if value in {"r", "residente"}:
                    resident = True
                elif value and value not in {"baja", "n a", "na"}:
                    resident = False
                flags[(name, month)] = resident
                if uid:
                    flags[(uid, month)] = resident
    excluded = defaultdict(set)
    for uid, name, month in rows.values_list(
        "user_id", "user", "month"
    ).distinct():
        canonical = normalize_name(name)
        if (
            canonical in CONFIRMED_RESIDENTS
            or flags.get((uid, month.month))
            or flags.get((canonical, month.month))
        ):
            excluded[month].add((uid, name))
    condition = Q(pk__in=[])
    for month, people in excluded.items():
        ids = {uid for uid, _ in people if uid}
        names = {name for uid, name in people if not uid}
        matches = Q(user_id__in=ids)
        if names:
            matches |= Q(user_id="", user__in=names)
        condition |= Q(month=month) & matches
    return rows.exclude(condition) if excluded else rows

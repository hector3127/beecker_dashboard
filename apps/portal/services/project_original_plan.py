"""Plan aprobado por bloque, guardado localmente con versiones."""

from apps.portal.models import ProjectOriginalPlan


def read_original_plan(
    project_id: str, *, history: bool = False
) -> dict | None:
    """Lee el bloque exacto; la sincronización no sobrescribe este plan."""
    rows = ProjectOriginalPlan.objects.filter(
        project_id=project_id.strip().upper()
    ).order_by("-revision")
    latest = rows.first()
    if latest is None:
        return None

    def serialize(row):
        return {
            "revision": row.revision,
            "start": row.start.isoformat() if row.start else "",
            "finish": row.finish.isoformat(),
            "stages": row.stages,
            "reason": row.reason,
            "actor": row.actor,
            "recorded_at": row.recorded_at.isoformat(),
        }

    result = serialize(latest)
    if history:
        result["history"] = [serialize(row) for row in rows]
    return result

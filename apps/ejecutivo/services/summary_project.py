"""Ficha exacta de un bloque del inventario publicado de Azure Summary."""

from django.conf import settings

from apps.datastore.models import EvaExtraction, EvaScopeSnapshot
from apps.ejecutivo.services.azure_completion_date import block_completion_date
from apps.portal.services.eva2 import build_eva2_project
from core.utils.cell_types import SheetRow


def summary_project_row(project_id: str) -> SheetRow | None:
    """No requiere Sheets ni inventa equivalencias entre bloques hermanos."""
    if not settings.AZURE_STORE_ENABLED:
        return None
    run = (
        EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .first()
    )
    if run is None:
        return None
    blocks = list(
        EvaScopeSnapshot.objects.filter(
            source__extraction=run, project_id__iexact=project_id.strip()
        )[:2]
    )
    if len(blocks) != 1:
        return None
    row = blocks[0].row
    fields = row.get("fields") or {}
    return {
        "ID_Proyecto": blocks[0].project_id,
        "Nombre": fields.get("project_name") or project_id,
        "Cliente": fields.get("client") or "",
        "Servicio": fields.get("service") or "",
        "Delivery Manager": fields.get("delivery_manager") or "",
        "Estado": row.get("business_status") or "",
        "Budget_Hrs": row.get("budget"),
        "Fecha_Inicio": row.get("iteration_start") or "",
        "Fecha_Fin_Estimada": row.get("iteration_finish") or "",
        "_fuente": "Azure Summary",
    }


def summary_project_closure(project_id: str) -> dict | None:
    """La evidencia de cierre publicada que usa el inventario EVA1."""
    if not settings.AZURE_STORE_ENABLED:
        return None
    run = (
        EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .first()
    )
    if run is None:
        return None
    blocks = list(
        EvaScopeSnapshot.objects.filter(
            source__extraction=run, project_id__iexact=project_id.strip()
        )[:2]
    )
    if len(blocks) != 1:
        return None
    metric = blocks[0].row.get("eva_metrics") or {}
    # Misma prioridad que EVA1; el calendario queda como respaldo en la vista.
    stage = (
        "Suspendido"
        if blocks[0].row.get("business_status") == "Suspendido"
        else metric.get("status")
        if not metric.get("azure_pending", True)
        and metric.get("status") in {"Discovery", "Development", "Deployment"}
        else None
    )
    return {
        "stage": stage,
        "available": bool(metric.get("closure_confirmed"))
        and not metric.get("azure_pending", True),
        "closed": bool(metric.get("closed"))
        and bool(metric.get("closure_confirmed"))
        and not metric.get("azure_pending", True),
        "status": metric.get("status") or "Pendiente",
        "source": "Azure Epics",
        "date": block_completion_date(blocks[0]),
        "quality": published_quality(blocks[0].row, run.cut.isoformat()),
    }


def published_quality(row: dict, cut: str) -> dict:
    """Los mismos pendientes en rojo de EVA, con su corte publicado."""
    metric = row.get("eva_metrics") or {}
    keys = ("discovery", "development", "deployment")
    work_items = metric.get("wi") or {}
    dates = {
        key: [
            s["finish"]
            for s in row.get("stages", [])
            if str(s.get("stage", "")).lower() == key and s.get("finish")
        ]
        for key in keys
    }
    if metric.get("azure_pending", True) or any(
        key not in work_items or not dates[key] for key in keys
    ):
        return {"available": False, "cut": cut, "stages": []}
    project = build_eva2_project(
        {
            **metric,
            "etapas": {
                key: {"cerrada": any(end < cut for end in dates[key])}
                for key in keys
            },
        }
    )
    stages = [
        {
            "name": key.capitalize(),
            "pending": stage.pending,
            "alert": stage.alert,
            "overduePending": stage.pending if stage.alert else 0,
        }
        for key, stage in zip(keys, project.stages[:3], strict=True)
    ]
    return {
        "available": True,
        "cut": cut,
        "stages": stages,
        "pending": sum(stage["overduePending"] for stage in stages),
    }


def prefer_summary_row(rows, project_id):
    """Ficha vigente de Azure; Sheets sólo complementa campos no publicados."""
    summary = summary_project_row(project_id)
    if summary is None or str(summary.get("Servicio", "")).upper() not in {
        "IXB",
        "RAAS",
        "SAAS",
    }:
        return rows, None
    previous = next((r for r in rows if r.get("ID_Proyecto") == project_id), {})
    merged = {**previous, **summary}
    return [r for r in rows if r.get("ID_Proyecto") != project_id] + [
        merged
    ], merged


def summary_stage_counts(project_id):
    """Conteos del bloque publicado, sin consultas a proveedores."""
    if not settings.AZURE_STORE_ENABLED:
        return None
    run = (
        EvaExtraction.objects.filter(
            published=True, metrics__kind="summary_inventory"
        )
        .order_by("-pk")
        .first()
    )
    if run is None:
        return None
    block = EvaScopeSnapshot.objects.filter(
        source__extraction=run, project_id__iexact=project_id.strip()
    ).first()
    if block is None:
        return None
    metric = block.row.get("eva_metrics") or {}
    if metric.get("azure_pending", True):
        return None
    return {
        stage: (value.get("cerrados", 0), value.get("total", 0))
        for stage, value in (metric.get("wi") or {}).items()
    }

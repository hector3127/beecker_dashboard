"""La explicación conserva las entradas del cálculo vigente de avance."""

from datetime import datetime

from apps.ejecutivo.services.history_stages import estimate_stage_progress
from apps.ejecutivo.services.project_dashboard import (
    limit_by_work_items,
    progress_breakdown,
)


def test_breakdown_explains_work_item_limit_without_changing_result():
    now = datetime(2026, 11, 27, 12)
    phases = [{"estado": "Completado"} for _ in range(3)]
    counts = {"general": (7, 20)}
    detail = progress_breakdown(phases, counts, now)
    assert detail["pctFases"] == 100
    assert detail["pctWorkItems"] == 35
    assert detail["workItemsCerrados"] == 7
    assert detail["workItemsTotal"] == 20
    assert (
        limit_by_work_items(estimate_stage_progress(phases, now), counts).pct
        == 35
    )


def test_empty_work_items_remain_missing_instead_of_zero():
    detail = progress_breakdown([], {}, datetime(2026, 11, 27))
    assert detail["pctFases"] is None
    assert detail["pctWorkItems"] is None
    assert detail["workItemsTotal"] == 0

"""The IA tab restores actual DB history without a model or file cache."""

from pathlib import Path
from unittest.mock import Mock

import pytest
from django.core.cache import cache
from django.utils import timezone
from playwright.sync_api import expect

from apps.daily.ai_rpc import build_ixs_store as native_store
from apps.daily.services.ixs_ai import read_analysis as native_analysis
from apps.datastore.models import SheetSnapshot
from tests.e2e.test_aer_executive import fixed_day as fixed_day
from tests.e2e.test_ixs_ai_sources import enter
from tests.e2e.test_ixs_ai_sources import ia as ia
from tests.e2e.test_ixs_ai_sources import ixs as ixs
from tests.e2e.test_ixs_ai_sources import planning as planning
from tests.e2e.test_project_detail_entry import project_detail as project_detail

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("width", [1450, 390])
def test_ia_history_reload_reads_confirmed_database_rows(
    portal,
    ia,
    fixed_day,
    settings,
    monkeypatch,
    width,
):
    from apps.portal.api import project_ai as api

    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(api.ai_rpc, "build_ixs_store", native_store)
    monkeypatch.setattr(api.ixs_ai, "read_analysis", native_analysis)
    for name in ("get", "set", "delete"):
        monkeypatch.setattr(
            cache, name, Mock(side_effect=AssertionError("File cache"))
        )
    monkeypatch.setattr(
        api.ai_rpc, "build_claude", Mock(side_effect=AssertionError("AI call"))
    )
    SheetSnapshot.objects.create(
        name="IXS_IA_Analisis",
        synced_at=timezone.now(),
        rows=[
            ["Proyecto", "Fecha", "Análisis JSON", "Evidencias JSON"],
            [
                "AMK.008",
                "2026-11-30",
                '{"resumen":[{"texto":"Análisis desde base",'
                '"evidencias":[]}],"hallazgos":[],"recomendaciones":[],"alertas":[]}',
                "[]",
            ],
        ],
    )
    portal.set_viewport_size({"width": width, "height": 1000})
    enter(portal)
    expect(portal.locator("#ixs-tab-contenido")).to_contain_text(
        "Análisis desde base"
    )
    portal.reload()
    portal.locator(".ixs-nav").get_by_role(
        "button", name="IA", exact=True
    ).click()
    expect(portal.locator("#ixs-tab-contenido")).to_contain_text(
        "Análisis desde base"
    )
    assert portal.evaluate(
        "document.documentElement.scrollWidth <= innerWidth+1"
    )
    output = Path("outputs/ai-database-20261130")
    output.mkdir(parents=True, exist_ok=True)
    portal.screenshot(path=str(output / f"ia-{width}.png"), full_page=True)

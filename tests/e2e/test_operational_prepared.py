"""Prepared EVA reports keep the approved responsive controls and CSP."""

import pytest
from playwright.sync_api import expect

from apps.portal.services import operational_results as store
from apps.portal.services.summary_inventory import inventory_rows
from tests.e2e.test_eva_native import native_site, observed  # noqa: F401, F811
from tests.portal.test_eva4 import TODAY
from tests.portal.test_eva4_api import report

pytestmark = pytest.mark.django_db(transaction=True)


def fail(*args, **kwargs):
    raise AssertionError("A prepared report must be read")


def test_missing_prepared_eva4_explains_why_the_report_is_empty(
    portal, settings, monkeypatch, enforced_csp
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(store.timezone, "localdate", lambda: TODAY)
    monkeypatch.setattr("apps.portal.services.eva4._calculate_eva4", fail)
    portal.goto(portal.base + "/operativa/eva-4/")
    expect(portal.locator("#eva4-error")).to_contain_text(
        "EVA-04 pendiente de preparar para 2026-10"
    )
    expect(portal.locator(".eva4-kpis")).to_have_count(0)


@pytest.mark.parametrize("width", [1450, 390])
def test_prepared_eva4_keeps_filters_without_source_recalculation(
    portal, settings, monkeypatch, enforced_csp, width
):
    from tests.e2e.test_eva4 import filter_client_column

    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(store.timezone, "localdate", lambda: TODAY)
    with store.preparation_scope() as state:
        store.stage("eva4", {"month": "2026-10"}, report())
        store.publish(state, store.identity("eva4")["source_revision"])
    monkeypatch.setattr("apps.portal.services.eva4._calculate_eva4", fail)
    errors = []
    portal.on("pageerror", lambda error: errors.append(str(error)))
    portal.set_viewport_size({"width": width, "height": 950})
    portal.goto(portal.base + "/operativa/eva-4/")
    expect(portal.locator("#eva4-count")).to_have_text(
        "3 de 3 procesos activos"
    )
    filter_client_column(portal, "cagsa")
    expect(portal.locator("#eva4-count")).to_have_text(
        "1 de 3 procesos activos"
    )
    assert portal.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors


def test_new_profitability_source_update_keeps_existing_eva4_ready(
    portal, settings, monkeypatch, enforced_csp
):
    from apps.profitability.sources import save_source
    from core.data_cache import read_revision

    settings.OPERATIONAL_PREPARED_ENABLED = True
    monkeypatch.setattr(store.timezone, "localdate", lambda: TODAY)
    with store.preparation_scope() as state:
        store.stage("eva4", {"month": "2026-10"}, report())
        store.publish(state, read_revision())
    monkeypatch.setattr("apps.portal.services.eva4._calculate_eva4", fail)
    portal.goto(portal.base + "/operativa/eva-4/")
    expect(portal.locator("#eva4-count")).to_have_text(
        "3 de 3 procesos activos"
    )
    revision = read_revision()
    save_source("Clientes", [["Cliente"], ["Cuenta de la nueva integración"]])
    portal.reload()
    expect(portal.locator("#eva4-count")).to_have_text(
        "3 de 3 procesos activos"
    )
    expect(portal.locator("#eva4-error")).to_be_empty()
    assert read_revision() == revision


@pytest.mark.parametrize("width", [1450, 390])
def test_prepared_eva1_keeps_projection_and_export(
    page,
    live_server,
    native_site,  # noqa: F811
    settings,
    monkeypatch,
    enforced_csp,
    width,
):
    run, rows = inventory_rows(cut=native_site.cut, eva_active=True)
    settings.OPERATIONAL_PREPARED_ENABLED = True
    with store.preparation_scope() as state:
        store.stage(
            "eva1",
            {"cut": native_site.cut.isoformat()},
            {"extraction_id": run.pk, "rows": rows},
        )
        store.publish(state, store.identity("eva1")["source_revision"])
    monkeypatch.setattr(
        "apps.portal.services.eva_inventory_view.inventory_rows", fail
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_viewport_size({"width": width, "height": 950})
    page.goto(live_server.url + "/operativa/eva-1/")
    expect(page.locator("#eva-table")).to_contain_text("AMK.012_S1")
    with page.expect_download() as download:
        page.locator("#eva-export").click()
    assert download.value.suggested_filename == "EVA1_IXB_RaaS.csv"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors

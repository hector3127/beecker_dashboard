"""A sync from one process must preserve the other known web cutoff."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from unittest.mock import Mock, patch

import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.portal.models import OperationalPreparation
from apps.portal.services import operational_details as details
from apps.portal.services import operational_results as store
from apps.portal.services.capacity_cutoff import (
    applied_cutoff,
    configured_cutoff,
    cutoff_for,
)
from apps.portal.services.facturability_loader import (
    MonthSources,
    load_month_sources,
)
from core.data_cache import bump_revision, read_revision

pytestmark = pytest.mark.django_db
CUT25 = "2026-11-25T23:00:00-06:00"
CUT27 = "2026-11-27T23:00:00-06:00"


def seed(cut):
    with applied_cutoff(cut), store.preparation_scope() as state:
        store.stage(
            "facturability",
            {"month": "2026-11"},
            asdict(MonthSources("2026-11", {"ok": True, "cut": cut})),
        )
        store.publish(state, read_revision())


def test_known_web_cutoff_survives_sync_from_different_cutoff(
    settings, monkeypatch
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = CUT25
    seed(CUT25)
    seed(CUT27)
    bump_revision()
    with applied_cutoff(CUT27):
        assert load_month_sources("2026-11").error
    calculate = Mock(
        side_effect=lambda month: MonthSources(
            month, {"ok": True, "cut": configured_cutoff()}
        )
    )
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        calculate,
    )
    assert details.prepare_known_facturability_cuts()["ok"]
    assert calculate.call_count == 2
    with patch(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        side_effect=AssertionError,
    ):
        for cut in [CUT25, CUT27]:
            with applied_cutoff(cut):
                assert load_month_sources("2026-11").gse["cut"] == cut
        assert details.prepare_known_facturability_cuts()["ok"]
    assert settings.OPERATIONS_CAPACITY_CUTOFF == CUT25
    assert (
        OperationalPreparation.objects.filter(kind="facturability").count() == 4
    )


def test_metadata_preserves_legacy_signature_and_saved_read(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.OPERATIONS_CAPACITY_CUTOFF = CUT25
    plain = store.identity("facturability", {"month": "2026-11"})
    assert plain["parameters"]["capacity_cutoff"] == CUT25
    assert (
        store.identity(
            "facturability", {"month": "2026-11", "capacity_cutoff": CUT27}
        )
        == plain
    )
    seed(CUT25)
    OperationalPreparation.objects.update(parameters={"month": "2026-11"})
    assert not load_month_sources("2026-11").error


def test_job_cutoff_is_isolated_restored_and_validated(settings):
    settings.OPERATIONS_CAPACITY_CUTOFF = CUT25
    with applied_cutoff(CUT27):
        assert cutoff_for("2026-11").day == 27
        with ThreadPoolExecutor(max_workers=1) as worker:
            assert worker.submit(configured_cutoff).result() == CUT25
        with applied_cutoff(""):
            assert cutoff_for("2026-11") is None
        assert configured_cutoff() == CUT27
    assert configured_cutoff() == CUT25
    with pytest.raises(ImproperlyConfigured):
        with applied_cutoff("2026-11-27T23:00:00"):
            pass


def test_known_cut_preparation_keeps_failure_reason_and_atomicity(
    settings, monkeypatch
):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    seed(CUT27)
    bump_revision()
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        lambda month: MonthSources(month, error="GSE incompleto"),
    )
    assert (
        "GSE incompleto" in details.prepare_known_facturability_cuts()["error"]
    )
    with applied_cutoff(CUT27):
        assert load_month_sources("2026-11").error == "GSE incompleto"
    bump_revision()
    monkeypatch.setattr(
        store, "publish", Mock(side_effect=ValueError("changed"))
    )
    with pytest.raises(ValueError, match="changed"):
        details.prepare_known_facturability_cuts()
    with applied_cutoff(CUT27):
        assert "pendiente" in load_month_sources("2026-11").error

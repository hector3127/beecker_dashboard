"""Standalone ROC source refresh also refreshes dependent billability cuts."""

from datetime import date
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.management import CommandError, call_command

from apps.portal.services import commercial_prepared, prepared_refresh
from apps.portal.services import financial_results as finance
from apps.portal.services import operational_results as operations

pytestmark = pytest.mark.django_db


@pytest.fixture
def jobs(monkeypatch):
    monkeypatch.setattr(finance, "enabled", lambda: True)
    monkeypatch.setattr(operations, "enabled", lambda: True)
    calls = []
    for name, module in (
        ("financial", finance),
        ("operational", operations),
        ("commercial", commercial_prepared),
    ):
        monkeypatch.setattr(
            module,
            "prepare_known_periods",
            lambda key=name: calls.append(key) or [{"ok": True}],
        )
    return calls


def test_refresh_keeps_same_job_order_and_reports_partial_data(
    jobs, monkeypatch
):
    monkeypatch.setattr(
        finance,
        "prepare_known_periods",
        lambda: (
            jobs.append("financial") or [{"ok": False, "error": "Missing link"}]
        ),
    )
    reports = []
    assert prepared_refresh.refresh(lambda *args: reports.append(args)) == []
    assert jobs == ["financial", "operational", "commercial"]
    assert ("Finanzas", "Missing link") in reports


def test_failed_job_does_not_skip_remaining_preparations(jobs, monkeypatch):
    monkeypatch.setattr(
        finance,
        "prepare_known_periods",
        Mock(side_effect=ValueError("Failure")),
    )
    assert prepared_refresh.refresh(lambda *args: None) == ["Finanzas: Failure"]
    assert jobs == ["operational", "commercial"]


def test_disabled_modes_do_not_prepare_anything(jobs, monkeypatch):
    monkeypatch.setattr(finance, "enabled", lambda: False)
    monkeypatch.setattr(operations, "enabled", lambda: False)
    assert prepared_refresh.refresh(lambda *args: None) == []
    assert not jobs


def test_standalone_roc_command_prepares_after_source_commit(jobs, monkeypatch):
    from apps.portal.management.commands import sync_roc_clockify as command

    def sync(*args):
        jobs.append("source")
        return SimpleNamespace(
            entry_count=12, total_seconds=3600, end_date=date(2026, 11, 27)
        )

    monkeypatch.setattr(command, "sync_roc", sync)
    call_command("sync_roc_clockify", hasta="2026-11-27", stdout=StringIO())
    assert jobs == ["source", "financial", "operational", "commercial"]


def test_preparation_failure_clearly_preserves_saved_roc_result(
    jobs, monkeypatch
):
    from apps.portal.management.commands import sync_roc_clockify as command

    sync = Mock(
        return_value=SimpleNamespace(
            entry_count=12, total_seconds=3600, end_date=date(2026, 11, 27)
        )
    )
    monkeypatch.setattr(command, "sync_roc", sync)
    monkeypatch.setattr(
        operations,
        "prepare_known_periods",
        Mock(side_effect=ValueError("Error")),
    )
    output = StringIO()
    with pytest.raises(CommandError, match="corte ROC quedó guardado"):
        call_command("sync_roc_clockify", hasta="2026-11-27", stdout=output)
    sync.assert_called_once()
    assert "Guardados: 12" in output.getvalue()
    assert jobs == ["financial", "commercial"]


def test_roc_command_restores_month_invalidated_by_source_revision(
    jobs, monkeypatch
):
    from dataclasses import asdict

    from apps.portal.management.commands import sync_roc_clockify as command
    from apps.portal.services import operational_details
    from apps.portal.services.facturability_loader import (
        MonthSources,
        load_month_sources,
    )
    from core.data_cache import bump_revision, read_revision

    expected = MonthSources("2026-11", {"ok": True, "detalle": [{"horas": 84}]})
    with operations.preparation_scope() as state:
        operations.stage(
            "facturability", {"month": "2026-11"}, asdict(expected)
        )
        operations.publish(state, read_revision())

    def sync(*args):
        bump_revision()
        assert "pendiente de preparar" in load_month_sources("2026-11").error
        return SimpleNamespace(
            entry_count=12, total_seconds=3600, end_date=date(2026, 11, 27)
        )

    def prepare():
        operational_details.prepare_facturability_month("2026-11")
        return [{"ok": True}]

    monkeypatch.setattr(command, "sync_roc", sync)
    monkeypatch.setattr(operations, "prepare_known_periods", prepare)
    monkeypatch.setattr(
        "apps.portal.services.facturability_loader._calculate_month_sources",
        lambda month: expected,
    )
    call_command("sync_roc_clockify", hasta="2026-11-27", stdout=StringIO())
    assert load_month_sources("2026-11") == expected

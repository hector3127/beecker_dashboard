"""Shared refresh admission, expiration and worker fencing without files."""

from datetime import timedelta
from unittest.mock import Mock
from uuid import uuid4

import pytest
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.datastore.services.locks import sync_lock
from apps.portal.models import DashboardRefresh
from apps.portal.services import executive_refresh as refresh
from apps.portal.services import refresh_state as state
from apps.portal.services.executive_period import applied, parse
from core.utils.source_refresh import force_sources

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def database_mode(settings, monkeypatch):
    settings.OPERATIONAL_PREPARED_ENABLED = True
    settings.FINANCIAL_PREPARED_ENABLED = True
    refresh._pending.clear()
    executor = Mock()
    monkeypatch.setattr(refresh, "_executor", executor)
    monkeypatch.setattr(refresh, "close_old_connections", Mock())
    for method in ("get", "set", "delete", "get_many", "set_many"):
        monkeypatch.setattr(
            cache, method, Mock(side_effect=AssertionError("File cache"))
        )
    yield executor
    refresh._pending.clear()


def run_worker(executor):
    call = executor.submit.call_args
    call.args[0](*call.args[1:])


def expire(key):
    DashboardRefresh.objects.filter(pk=key).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )


@pytest.mark.parametrize("partial", [False, True])
def test_claim_lifecycle_matches_public_contract(partial):
    assert state.status("one") == {"state": "idle"}
    token, status = state.claim("one", 3600, 2)
    assert token and status == {"state": "queued"}
    assert state.transition("one", token, "running", 3600)
    assert state.status("one") == {"state": "running"}
    assert state.transition("one", token, "ready", 3600, partial=partial)
    assert state.status("one") == {"state": "ready", "partial": partial}
    assert not state.transition("one", token, "failed", 3600)


def test_period_and_force_context_survive_request(database_mode, monkeypatch):
    period = parse({"periodo": "mes", "anio": "2026", "mes": "9"})
    seen = []
    monkeypatch.setattr(
        refresh,
        "_prepare",
        lambda query: seen.append((query, force_sources.get())) or True,
    )
    with applied(period):
        assert refresh.request_refresh(force=True) == {"state": "queued"}
        key = refresh.status_key()
    run_worker(database_mode)
    assert "mes=9" in seen[0][0] and seen[0][1] is True
    assert force_sources.get() is False
    assert state.status(key) == {"state": "ready", "partial": True}
    assert refresh.refresh_status() == {"state": "idle"}
    assert not refresh._pending


def test_shared_duplicate_and_queue_limit_ignore_process_memory(database_mode):
    assert refresh.request_refresh() == {"state": "queued"}
    refresh._pending.clear()  # Another process has no local pending keys.
    assert refresh.request_refresh() == {"state": "queued"}
    database_mode.submit.assert_called_once()
    with applied(parse({"periodo": "mes", "anio": "2026", "mes": "9"})):
        assert refresh.request_refresh() == {"state": "queued"}
    with applied(parse({"periodo": "mes", "anio": "2026", "mes": "10"})):
        assert refresh.request_refresh() == {"state": "busy"}
    assert database_mode.submit.call_count == 2


def test_running_duplicate_is_not_resubmitted(database_mode):
    refresh.request_refresh()
    row = DashboardRefresh.objects.get()
    assert state.transition(row.pk, row.token, "running", 3600)
    assert refresh.request_refresh(force=True) == {"state": "running"}
    database_mode.submit.assert_called_once()


def test_expired_worker_cannot_write_newer_claim():
    old, _ = state.claim("one", 3600, 2)
    assert state.transition("one", old, "running", 3600)
    expire("one")
    assert state.status("one") == {"state": "idle"}
    new, _ = state.claim("one", 3600, 2)
    assert new != old
    assert not state.transition("one", old, "ready", 3600)
    assert not state.transition("one", old, "failed", 3600)
    assert state.status("one") == {"state": "queued"}


def test_expired_queued_worker_does_not_start(database_mode, monkeypatch):
    prepare = Mock()
    monkeypatch.setattr(refresh, "_prepare", prepare)
    refresh.request_refresh()
    expire(refresh.status_key())
    run_worker(database_mode)
    prepare.assert_not_called()
    assert refresh.refresh_status() == {"state": "idle"}
    assert not refresh._pending


def test_worker_failure_records_failed_and_releases_slot(
    database_mode, monkeypatch
):
    monkeypatch.setattr(
        refresh, "_prepare", Mock(side_effect=ValueError("offline"))
    )
    refresh.request_refresh()
    run_worker(database_mode)
    assert refresh.refresh_status() == {"state": "failed"}
    assert not refresh._pending
    assert refresh.request_refresh() == {"state": "queued"}


@pytest.mark.parametrize("failure", [RuntimeError, ValueError])
def test_submission_failure_is_recorded(database_mode, failure):
    database_mode.submit.side_effect = failure("executor stopped")
    if failure is RuntimeError:
        assert refresh.request_refresh() == {"state": "failed"}
    else:
        with pytest.raises(ValueError):
            refresh.request_refresh()
    assert refresh.refresh_status() == {"state": "failed"}
    assert not refresh._pending


def test_admission_lock_contention_is_bounded():
    with sync_lock("portal:refresh:admission", 30) as acquired:
        assert acquired
        assert state.claim("one", 3600, 2) == (None, {"state": "busy"})
    assert not DashboardRefresh.objects.exists()


@pytest.mark.parametrize("target", ["queued", "unknown"])
def test_unknown_transition_is_rejected(target):
    token, _ = state.claim("one", 3600, 2)
    with pytest.raises(ValueError):
        state.transition("one", token, target, 3600)
    assert state.status("one") == {"state": "queued"}


def test_ready_cannot_be_published_without_running():
    token, _ = state.claim("one", 3600, 2)
    assert not state.transition("one", token, "ready", 3600)
    assert not state.transition("one", uuid4(), "running", 3600)


@pytest.mark.parametrize("terminal", ["ready", "failed"])
def test_expired_terminal_state_is_not_reported_as_current(terminal):
    token, _ = state.claim("one", 3600, 2)
    state.transition("one", token, "running", 3600)
    state.transition("one", token, terminal, 3600)
    expire("one")
    assert state.status("one") == {"state": "idle"}
    token2, _ = state.claim("one", 3600, 2)
    assert token2 != token
    assert DashboardRefresh.objects.count() == 1


def test_model_rejects_unknown_state():
    with pytest.raises(IntegrityError), transaction.atomic():
        DashboardRefresh.objects.create(
            key="one",
            token=uuid4(),
            state="invented",
            expires_at=timezone.now(),
        )


def test_api_status_keeps_permissions_and_no_store(
    client, enforced, monkeypatch
):
    monkeypatch.setattr(
        "apps.portal.services.financial_cache.cached_financial_snapshot",
        lambda: {},
    )
    monkeypatch.setattr(
        "apps.portal.services.executive_operations.cached_operations_snapshot",
        lambda: {},
    )
    url = "/api/v1/screens/executive/actualizar/"
    assert client.get(url).status_code in (401, 403)
    enforced("finance", caps=frozenset({"view_executive"}))
    response = client.get(url)
    assert response.status_code == 200
    assert response["Cache-Control"] == "no-store"
    assert response.json()["data"]["state"] == "idle"
    assert not DashboardRefresh.objects.exists()
    response = client.post(url)
    assert response.status_code == 200
    assert response.json()["data"]["state"] == "queued"
    assert response["Cache-Control"] == "no-store"
    from django.test import Client

    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.cookies = client.cookies
    assert csrf_client.post(url).status_code == 403


def test_financial_only_mode_also_shares_status(settings):
    settings.OPERATIONAL_PREPARED_ENABLED = False
    assert state.enabled()
    assert refresh.request_refresh() == {"state": "queued"}


def test_completed_cut_is_untouched_on_worker_failure(
    database_mode, monkeypatch
):
    from apps.datastore.services.evidence_store import store_document
    from apps.portal.models import OperationalPreparation

    document = store_document({"total": 123})
    row = OperationalPreparation.objects.create(
        signature="x" * 64,
        kind="executive_summary",
        as_of=timezone.localdate(),
        source_revision="original",
        document=document,
    )
    previous = list(OperationalPreparation.objects.values())
    monkeypatch.setattr(
        refresh, "_prepare", Mock(side_effect=ValueError("offline"))
    )
    refresh.request_refresh()
    run_worker(database_mode)
    assert list(OperationalPreparation.objects.values()) == previous
    row.refresh_from_db()
    assert row.complete

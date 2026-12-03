"""Base ROC: aislamiento, precisión, publicación y consulta de registros."""

from datetime import date
from unittest.mock import Mock

import pytest
from django.utils import timezone

from apps.datastore.models import SheetSnapshot
from apps.portal.models import RocClockifyEntry, RocClockifyImport
from apps.portal.services import roc_clockify as source

pytestmark = pytest.mark.django_db


def raw_entry(key="entry", day="2026-01-02"):
    return {
        "_id": key,
        "userId": "person",
        "userName": "Persona ROC",
        "projectName": "ROC.AMK.001",
        "clientName": "Aramark",
        "description": "=Formula",
        "billable": True,
        "type": "REGULAR",
        "timeInterval": {
            "start": day + "T09:00:00-06:00",
            "end": day + "T09:15:01-06:00",
            "duration": 901,
        },
    }


def report(rows, expected=None):
    response = Mock()
    response.json.return_value = {
        "timeentries": rows,
        "totals": [
            {"entriesCount": len(rows) if expected is None else expected}
        ],
    }
    return response


def catalog():
    SheetSnapshot.objects.create(
        name="Servicios",
        rows=[["ROC ID", "Service"], ["ROC.AMK.001", "RaaS"]],
        row_count=2,
        synced_at=timezone.now(),
    )


def load(monkeypatch):
    catalog()
    client = Mock()
    client.post_workspace_report.return_value = report([raw_entry()])
    monkeypatch.setattr(source, "ClockifyClient", lambda key: client)
    monkeypatch.setattr(source, "find_group", lambda *args: "roc-group")
    run = source.sync_roc(
        "secret", "workspace", date(2026, 1, 2), lambda _: None
    )
    return run, client


def test_import_raw_fields_precision_and_idempotence(monkeypatch):
    run, client = load(monkeypatch)
    row = RocClockifyEntry.objects.get()
    assert row.duration_seconds == run.total_seconds == 901
    assert row.service == "RAAS"
    assert row.raw == raw_entry()
    assert row.entry_date == date(2026, 1, 2)
    assert row.group == "ROC"
    payload = client.post_workspace_report.call_args.args[1]
    assert payload["userGroups"]["ids"] == ["roc-group"]
    assert payload["dateRangeEnd"] == "2026-01-02T23:59:59.999"
    source.sync_roc("secret", "workspace", date(2026, 1, 2), lambda _: None)
    assert RocClockifyEntry.objects.count() == 1


def test_failed_download_preserves_previous_import(monkeypatch):
    run, client = load(monkeypatch)
    client.post_workspace_report.return_value = report(
        [raw_entry()], expected=2
    )
    with pytest.raises(ValueError, match="incompleto"):
        source.sync_roc("secret", "workspace", date(2026, 1, 2))
    assert RocClockifyImport.objects.count() == 1
    assert RocClockifyEntry.objects.get().import_run_id == run.pk


def test_does_not_classify_internal_or_similar_project():
    mapping = {"ROC.AMK.001": "RAAS"}
    assert source.classify("ROC.AMK.001 - Soporte", mapping) == "RAAS"
    assert source.classify("ROC.AMK.0010", mapping) == ""
    assert source.classify("Comida", mapping) == ""


def test_duplicate_bots_do_not_duplicate_service_mapping():
    catalog()
    sheet = SheetSnapshot.objects.get()
    sheet.rows.append(["ROC.AMK.001", "RaaS"])
    sheet.save()
    assert source.service_map() == {"ROC.AMK.001": "RAAS"}
    sheet.rows.append(["ROC.AMK.001", "ROC"])
    sheet.save()
    assert source.service_map() == {"ROC.AMK.001": ""}


def test_out_of_range_entry_rejected():
    client = Mock()
    client.post_workspace_report.return_value = report(
        [raw_entry(day="2025-12-31")]
    )
    with pytest.raises(ValueError, match="fuera"):
        source.download(
            client, "w", "group", date(2026, 1, 1), date(2026, 1, 2), print
        )


def test_view_filters_csv_and_invalid_month(client, settings, monkeypatch):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    response = client.get("/operativa/capacidad-roc/?mes=2026-01")
    assert response.status_code == 200
    assert b"Persona ROC" in response.content
    assert response.context["totals"]["count"] == 1
    assert response.context["hours"] == pytest.approx(901 / 3600)
    assert (
        client.get("/operativa/capacidad-roc/?mes=2026-02").context["totals"][
            "count"
        ]
        == 0
    )
    assert (
        client.get(
            "/operativa/capacidad-roc/?mes=2026-01&persona=other"
        ).context["totals"]["count"]
        == 0
    )
    csv = client.get("/operativa/capacidad-roc/?mes=2026-01&formato=csv")
    assert csv.status_code == 200
    assert b"'=Formula" in csv.content
    assert client.get("/operativa/capacidad-roc/?mes=bad").status_code == 200


def test_view_requires_login(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = True
    assert client.get("/operativa/capacidad-roc/").status_code == 302


def test_empty_view(client, settings):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    response = client.get("/operativa/capacidad-roc/")
    assert response.status_code == 200
    assert b"Sin registros importados" in response.content


def test_failed_publication_rolls_back_previous_data(monkeypatch):
    run, _ = load(monkeypatch)
    monkeypatch.setattr(
        RocClockifyEntry.objects,
        "bulk_create",
        Mock(side_effect=ValueError("fallo al guardar")),
    )
    with pytest.raises(ValueError, match="guardar"):
        source.sync_roc("secret", "workspace", date(2026, 1, 2))
    assert RocClockifyEntry.objects.get().import_run_id == run.pk
    assert RocClockifyImport.objects.count() == 1


def test_repeated_page_is_rejected(monkeypatch):
    original = source.build_month_payload

    def small_page(month, page):
        payload = original(month, page)
        payload["detailedFilter"]["pageSize"] = 1
        return payload

    monkeypatch.setattr(source, "build_month_payload", small_page)
    client = Mock()
    client.post_workspace_report.return_value = report([raw_entry()], 2)
    with pytest.raises(ValueError, match="repetida"):
        source.download(
            client, "w", "roc", date(2026, 1, 1), date(2026, 1, 2), print
        )


def test_limited_scope_cannot_read_team_or_csv(settings):
    from types import SimpleNamespace

    from django.core.exceptions import PermissionDenied
    from django.test import RequestFactory

    from apps.access.checks import Access
    from apps.access.scope import AccessScope
    from apps.portal.roc_capacity import capacity

    for suffix in ("", "?formato=csv"):
        request = RequestFactory().get("/operativa/capacidad-roc/" + suffix)
        request.user = SimpleNamespace(is_authenticated=True)
        request._access = Access(
            frozenset({"view_operations"}),
            AccessScope(accounts=frozenset({"Aramark"})),
            enforced=True,
        )
        with pytest.raises(PermissionDenied):
            capacity(request)


def test_daily_matrix_reconciles_with_filtered_hours(
    client, settings, monkeypatch
):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    response = client.get("/operativa/capacidad-roc/?mes=2026-01")
    matrix = response.context["matrix"]
    assert matrix.paginator.count == 1
    record = matrix.object_list[0]
    assert len(record["days"]) == 31
    assert record["days"][0] is None
    assert record["days"][1] == pytest.approx(901 / 3600)
    assert record["hours"] == response.context["hours"]
    filtered = client.get(
        "/operativa/capacidad-roc/?mes=2026-01&persona=unknown"
    )
    assert filtered.context["matrix"].paginator.count == 0


def test_daily_csv_and_filters_share_same_rows(client, settings, monkeypatch):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    base = "/operativa/capacidad-roc/?mes=2026-01"
    response = client.get(base + "&formato=matriz_csv")
    assert response.status_code == 200
    assert b"2026-01-02" in response.content
    assert b"Persona ROC" in response.content
    empty = client.get(base + "&formato=matriz_csv&facturable=no")
    assert b"Persona ROC" not in empty.content
    found = client.get(base + "&buscar=Aramark&filas=50&vista=registros")
    assert found.context["totals"]["count"] == 1
    assert found.context["table_size"] == 50
    assert found.context["view_tab"] == "registros"


def test_installed_roc_api_preserves_population_and_capacity(
    client, settings, monkeypatch
):
    settings.PORTAL_LOGIN_REQUIRED = False
    settings.ACCESS_ENFORCED = False
    load(monkeypatch)
    monkeypatch.setattr(
        "apps.portal.services.roc_installed.read_team", lambda *args: []
    )
    response = client.get("/api/v1/screens/capacidad/roc/?mes=2026-01")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["ok"]
    assert data["rocSummary"]["capacity"] == 2560
    assert len(data["personas"]) == 1
    assert data["filas"][0]["facturable"] == "Facturable"
    assert sum(p["total"] for p in data["personas"]) == pytest.approx(
        901 / 3600
    )
    assert data["filas"][0]["daily"]["2026-01-02"] == pytest.approx(901 / 3600)


def test_confirmed_person_is_included_without_duplicate_entries():
    from zoneinfo import ZoneInfo

    from apps.datastore.models import ClockifyTimeEntry

    raw = raw_entry("jhoan")
    raw["userId"] = source.ROC_ADDITIONAL_USER_IDS[0]
    raw["userName"] = "Jhoan Ahumada Rivera"
    entry = source.build_entry(
        raw, date(2026, 1, 1), ZoneInfo("America/Mexico_City")
    )
    entry.save()
    rows = source.include_confirmed_people(
        {}, date(2026, 1, 1), date(2026, 1, 31)
    )
    assert list(rows) == ["jhoan"]
    assert rows["jhoan"][1].duration_seconds == 901
    remote = {"jhoan": (raw, entry)}
    source.include_confirmed_people(remote, date(2026, 1, 1), date(2026, 1, 31))
    assert remote["jhoan"][0] == raw
    assert ClockifyTimeEntry.objects.count() == 1
    assert not source.include_confirmed_people(
        {}, date(2026, 2, 1), date(2026, 2, 28)
    )


@pytest.mark.parametrize("expected", [0, 2])
def test_count_mismatch_retries_with_clean_month(expected):
    client = Mock()
    client.post_workspace_report.side_effect = [
        report([raw_entry("discarded")], expected),
        report([raw_entry("accepted")], 1),
    ]
    progress = Mock()
    rows = source.download(
        client, "w", "roc", date(2026, 1, 1), date(2026, 1, 2), progress
    )
    assert set(rows) == {"accepted"}
    assert client.post_workspace_report.call_count == 2
    assert any(
        "reintentando" in call.args[0] for call in progress.call_args_list
    )


def test_inconsistent_month_does_not_redownload_previous_month():
    client = Mock()
    client.post_workspace_report.side_effect = [
        report([raw_entry("jan")]),
        report([raw_entry("discard", "2026-02-01")], 0),
        report([raw_entry("feb", "2026-02-01")]),
    ]
    rows = source.download(
        client, "w", "roc", date(2026, 1, 1), date(2026, 2, 2), lambda _: None
    )
    assert set(rows) == {"jan", "feb"}
    assert [
        call.args[1]["dateRangeStart"][:7]
        for call in client.post_workspace_report.call_args_list
    ] == ["2026-01", "2026-02", "2026-02"]


def test_permanent_mismatch_stops_after_three_attempts(monkeypatch):
    run, client = load(monkeypatch)
    client.post_workspace_report.reset_mock()
    client.post_workspace_report.return_value = report([raw_entry("new")], 0)
    with pytest.raises(ValueError, match="3 intentos"):
        source.sync_roc("secret", "workspace", date(2026, 1, 2), lambda _: None)
    assert client.post_workspace_report.call_count == 3
    assert RocClockifyImport.objects.count() == 1
    assert RocClockifyEntry.objects.get().import_run_id == run.pk


def test_total_change_between_pages_retries_entire_month(monkeypatch):
    original = source.build_month_payload

    def payload(month, page):
        result = original(month, page)
        result["detailedFilter"]["pageSize"] = 1
        return result

    monkeypatch.setattr(source, "build_month_payload", payload)
    client = Mock()
    client.post_workspace_report.side_effect = [
        report([raw_entry("discard")], 1),
        report([], 2),
        report([raw_entry("accepted")], 1),
        report([], 1),
    ]
    rows = source.download(
        client, "w", "roc", date(2026, 1, 1), date(2026, 1, 2), lambda _: None
    )
    assert set(rows) == {"accepted"}
    assert [
        call.args[1]["detailedFilter"]["page"]
        for call in client.post_workspace_report.call_args_list
    ] == [1, 2, 1, 2]


def test_command_reports_sync_value_error_without_traceback(monkeypatch):
    from django.core.management import CommandError, call_command

    monkeypatch.setattr(
        "apps.portal.management.commands.sync_roc_clockify.sync_roc",
        Mock(side_effect=ValueError("Reporte incompleto")),
    )
    with pytest.raises(CommandError, match="Reporte incompleto"):
        call_command("sync_roc_clockify", hasta="2026-01-02", sin_preparar=True)

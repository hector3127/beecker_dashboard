"""Plan original local: aislamiento por bloque, historial y permisos."""

import pytest
from django.test import Client

from apps.portal.models import ProjectOriginalPlan

pytestmark = pytest.mark.django_db
BASE = "/api/v1/screens/proyectos/AMK.008_S5/plan-original/"


def save(client, **fields):
    stages = [
        {
            "name": "Discovery",
            "start": fields.pop("start", "2026-11-17"),
            "finish": "2026-11-20",
        },
        {"name": "Development", "start": "2026-11-21", "finish": "2026-12-15"},
        {
            "name": "Deployment",
            "start": "2026-12-16",
            "finish": fields.pop("finish", "2026-12-23"),
        },
    ]
    return client.post(
        BASE + "guardar/",
        {
            "revision": 0,
            "stages": stages,
            **fields,
        },
        content_type="application/json",
    )


def test_plan_persists_without_sheets_or_azure_and_keeps_history(client):
    assert client.get(BASE).json()["data"]["planOriginal"] is None
    assert save(client).status_code == 200
    assert (
        save(
            client,
            revision=1,
            finish="2026-12-20",
            reason="Corrección del plan aprobado",
        ).status_code
        == 200
    )
    plan = client.get(BASE).json()["data"]["planOriginal"]
    assert plan["finish"] == "2026-12-20"
    assert [row["finish"] for row in plan["history"]] == [
        "2026-12-20",
        "2026-12-23",
    ]
    assert plan["actor"] == "Sesión local"
    assert len(plan["stages"]) == 3
    assert plan["history"][1]["stages"][2]["finish"] == "2026-12-23"
    assert ProjectOriginalPlan.objects.count() == 2
    assert (
        client.get(BASE.replace("S5", "S4")).json()["data"]["planOriginal"]
        is None
    )


@pytest.mark.parametrize(
    "fields",
    [
        {"finish": "no es fecha"},
        {"finish": "2026-11-16"},
        {"finish": None},
        {"revision": -1},
        {"revision": 1},
    ],
)
def test_invalid_plan_is_not_saved(client, fields):
    assert save(client, **fields).status_code == 400
    assert not ProjectOriginalPlan.objects.exists()


def test_stale_revision_cannot_overwrite_and_edits_need_reason(client):
    save(client)
    assert save(client).status_code == 409
    assert save(client, revision=1).status_code == 400
    assert ProjectOriginalPlan.objects.count() == 1


@pytest.mark.parametrize(
    "stages",
    [
        [],
        [{"name": "Discovery", "start": "2026-11-17", "finish": "2026-11-20"}]
        * 3,
        [
            {"name": name, "start": "2026-11-17", "finish": "2026-11-20"}
            for name in ("Discovery", "Development")
        ],
    ],
)
def test_all_three_distinct_phases_are_required(client, stages):
    assert save(client, stages=stages).status_code == 400
    assert not ProjectOriginalPlan.objects.exists()


def test_legacy_versions_do_not_invent_phase_dates(client):
    ProjectOriginalPlan.objects.create(
        project_id="AMK.008_S5",
        revision=1,
        finish="2026-12-23",
        actor="Sesión local",
    )
    plan = client.get(BASE).json()["data"]["planOriginal"]
    assert plan["finish"] == "2026-12-23" and plan["stages"] == []


def test_authenticated_actor_is_recorded(client, django_user_model):
    user = django_user_model.objects.create_user(username="hector")
    client.force_login(user)
    save(client)
    row = ProjectOriginalPlan.objects.get()
    assert row.actor == "hector"
    assert [phase["name"] for phase in row.stages] == [
        "Discovery",
        "Development",
        "Deployment",
    ]


def test_read_only_user_and_limited_editor_cannot_write(client, enforced):
    from apps.access.scope import AccessScope

    enforced("reader", caps=frozenset({"view_operations"}))
    assert client.get(BASE).status_code == 200
    assert save(client).status_code == 403
    enforced(
        "limited",
        caps=frozenset({"edit_operations"}),
        scope=AccessScope.limited(accounts=["ACME"]),
    )
    assert save(client).status_code == 403
    assert not ProjectOriginalPlan.objects.exists()


def test_write_requires_csrf():
    response = save(Client(enforce_csrf_checks=True))
    assert response.status_code == 403
    assert not ProjectOriginalPlan.objects.exists()


def test_executive_attaches_local_plan_without_modifying_cached_source(
    client, monkeypatch
):
    cached = {"ok": True, "proyecto": {"id": "AMK.008_S5"}}
    monkeypatch.setattr(
        "apps.portal.api.project_detail.get_executive_dashboard",
        lambda *_: cached,
    )
    monkeypatch.setattr(
        "apps.portal.api.project_detail.summary_project_row", lambda *_: None
    )
    save(client)
    result = client.get(BASE.replace("plan-original/", "ejecutivo/")).json()[
        "data"
    ]
    assert result["planOriginal"]["finish"] == "2026-12-23"
    assert result["canEditOriginalPlan"] is True
    assert "planOriginal" not in cached

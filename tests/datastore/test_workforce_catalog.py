"""HR catalog adoption preserves manual aliases and rejects ID collisions."""

from datetime import date

import pytest

from apps.datastore.models import Person, PersonAlias
from apps.datastore.services.catalogs import CatalogResult, build_persons
from core.exceptions import DashboardError
from tests.portal.test_workforce_capacity import employee, entry
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


def test_hr_names_and_clockify_aliases_share_identity_without_old_roster(
    source,
):
    employee(source, name="Ana Ruiz")
    employee(source, name="Luis Sin Horas", uid="u2")
    entry(3, name="Ana Clockify")
    sheets = {
        "Bandas/rol": [
            ["Nombre", "ROL", "ID Clockify"],
            ["Obsoleto", "DEV", "wrong"],
        ]
    }
    build_persons(sheets, CatalogResult())
    ana = Person.objects.get(key="ana ruiz")
    assert ana.name == "Ana Ruiz"
    assert ana.clockify_user_id == "u1"
    assert PersonAlias.objects.get(key="ana clockify").person == ana
    assert Person.objects.get(key="luis sin horas").clockify_user_id == "u2"
    assert not Person.objects.filter(name="Obsoleto").exists()


def test_name_with_two_clockify_ids_remains_pending_and_keeps_hours(source):
    from apps.datastore.models import ClockifyTimeEntry

    employee(source, name="Ana")
    entry(3)
    entry(4, uid="u2", identity="e2")
    Person.objects.create(key="ana", name="Ana", clockify_user_id="obsolete")
    result = CatalogResult()
    build_persons({}, result)
    assert Person.objects.get(key="ana").clockify_user_id == ""
    assert result.warnings
    assert ClockifyTimeEntry.objects.count() == 2


def test_missing_hr_aborts_instead_of_erasing_catalog(source):
    Person.objects.create(key="kept", name="Kept")
    source.delete()
    with pytest.raises(DashboardError, match="conserva el catálogo"):
        build_persons({}, CatalogResult())
    assert Person.objects.filter(key="kept").exists()


def test_manual_alias_is_not_reassigned_to_hr(source):
    employee(source)
    target = Person.objects.create(
        key="manual", name="Manual", clockify_user_id="other"
    )
    alias = PersonAlias.objects.create(key="ana", person=target, manual=True)
    result = CatalogResult()
    build_persons({}, result)
    alias.refresh_from_db()
    target.refresh_from_db()
    assert alias.person == target
    assert target.clockify_user_id == "other"
    assert result.warnings


def test_confirmed_hr_id_survives_older_account_without_rewriting_hours(source):
    employee(source)
    entry(3)
    old = entry(4, uid="previous", identity="old")
    old.entry_date = date(2025, 3, 20)
    old.month = date(2025, 3, 1)
    old.save()
    result = CatalogResult()
    build_persons({}, result)
    assert Person.objects.get(key="ana").clockify_user_id == "u1"
    old.refresh_from_db()
    assert old.user_id == "previous"
    assert not result.warnings
    build_persons({}, CatalogResult())
    assert Person.objects.get(key="ana").clockify_user_id == "u1"


def test_undated_migrated_account_cannot_be_dismissed_as_historical(source):
    employee(source)
    entry(3)
    conflicting = entry(4, uid="other", identity="undated")
    conflicting.entry_date = None
    conflicting.save()
    result = CatalogResult()
    build_persons({}, result)
    assert Person.objects.get(key="ana").clockify_user_id == ""
    assert result.warnings

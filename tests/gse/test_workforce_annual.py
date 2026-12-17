"""Annual batches retain old months and use HR only after cutover."""

from types import SimpleNamespace

import pytest

from apps.gse.services.batch_read import (
    BatchCounts,
    read_batch_headers,
    read_batch_roster,
    read_batch_row,
)
from apps.gse.services.catalog import Catalog
from apps.gse.services.result_cache import ResultCache
from tests.portal.test_workforce_capacity import employee
from tests.portal.test_workforce_capacity import source as source

pytestmark = pytest.mark.django_db


class Reader:
    def sheet_exists(self, name):
        return name == "Bandas/rol"

    def read_values(self, name):
        return [
            ["Nombre", "ROL", "ID Clockify", "Noviembre", "Diciembre"],
            ["Ana", "QA", "u1", "B1", "B1"],
        ]


def test_batch_uses_hr_after_cutover_and_legacy_for_previous_month(source):
    employee(source)
    roster = read_batch_roster(SimpleNamespace(reader=Reader()), 2026)
    headers = read_batch_headers(
        [
            [
                "Project",
                "User",
                "Start Date",
                "Duration Decimal",
                "Task",
                "ID Registro",
                "ID Clockify",
                "Tags",
                "",
                "",
                "",
                "",
            ]
        ]
    )
    for day, expected in [("2026-11-03", "QA"), ("2026-12-03", "Dev")]:
        row = [
            "IXB.TEST.001",
            "Ana",
            day,
            2,
            "",
            "entry",
            "u1",
            "",
            "",
            "",
            "",
            "",
        ]
        result = read_batch_row(
            row, (headers, roster, Catalog()), (2026, "", 2), BatchCounts()
        )
        assert result["area"] == expected
        assert result["horas"] == 2
    assert result["banda"] == "C1,5"


def test_pure_hr_year_does_not_read_bands(source):
    employee(source)
    roster = read_batch_roster(SimpleNamespace(reader=object()), 2027)
    assert roster.hr.person("u1") is not None
    assert not roster.by_name


def test_annual_cache_changes_with_hr_without_touching_historical_keys(source):
    from datetime import date

    cache = ResultCache({}, "book", date(2026, 12, 15))
    new = cache._key(2026, "")
    old = cache._key(2025, "")
    source.revision += 1
    source.save(update_fields=["revision"])
    assert new != cache._key(2026, "")
    assert old == cache._key(2025, "")

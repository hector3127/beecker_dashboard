"""El resumen ROC conserva alcance, faltantes y conciliación del consumo."""

from apps.portal.services import roc_summary as service


def team(**changes):
    return {
        "capacity": 2640,
        "actual": 2200,
        "working_days": 22,
        "hours_per_day": 8,
        "resources": 15,
        "services": {"ROC": 1800, "": 400},
        "cut": "2026-10-31",
        "partial": False,
        **changes,
    }


def test_comparison_reconciles_internal_hours_and_uses_month_calendar(
    monkeypatch,
):
    monkeypatch.setattr(service, "monthly_summary", lambda month: team())
    result = service.build_summary(
        "2026-10",
        {
            "2026-10": {
                "committed": 2112,
                "services": {"ROC": 2112},
                "pending": 0,
            }
        },
    )
    row = result["months"][0]
    assert row["balance"] == 440
    assert row["utilization"] == 2200 / 2640 * 100
    assert row["fte_consumed"] == 12.5
    assert row["fte_required"] is None  # Servicios no es Budget contratado.
    assert sum(s["actual"] for s in row["services"]) == row["actual"]
    internal = next(
        s for s in row["services"] if s["service"].startswith("Sin")
    )
    assert internal["committed"] is None
    assert internal["difference"] is None
    roc = next(s for s in row["services"] if s["service"] == "ROC")
    assert roc["difference"] is None
    assert result["population_validated"] is False


def test_missing_sources_remain_pending_not_zero(monkeypatch):
    monkeypatch.setattr(
        service,
        "monthly_summary",
        lambda month: team(
            capacity=None,
            actual=None,
            resources=None,
            services={},
        ),
    )
    row = service.build_summary("2026-10", {"2026-10": None})["months"][0]
    for field in (
        "committed",
        "actual",
        "balance",
        "utilization",
        "fte_required",
    ):
        assert row[field] is None
    assert all(s["actual"] is None for s in row["services"])


def test_partial_month_and_catalog_keep_their_warnings(monkeypatch):
    monkeypatch.setattr(
        service,
        "monthly_summary",
        lambda month: team(
            partial=True,
            cut="2026-10-14",
        ),
    )
    row = service.build_summary(
        "2026-10",
        {
            "2026-10": {
                "committed": 0,
                "services": {"ROC": 0},
                "pending": 3,
            }
        },
    )["months"][0]
    assert row["partial"] is True and row["commitment_pending"] is None
    assert row["fte_required"] is None
    roc = next(s for s in row["services"] if s["service"] == "ROC")
    assert roc["difference"] is None
    assert roc["difference_percent"] is None

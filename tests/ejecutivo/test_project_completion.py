"""El cierre explícito no se confunde con el calendario de Azure."""

from datetime import date, datetime

from apps.ejecutivo.services.project_completion import project_completion
from apps.ejecutivo.services.project_dashboard import (
    ExecutiveSources,
    build_executive_dashboard,
)

TODAY = date(2026, 11, 25)


def event(
    pid="AMK.004_CR",
    marker="",
    status="Deployment",
    start="2026-10-15",
    finish="2026-10-20",
):
    return {
        "Project ID": pid,
        "": marker,
        "Status": status,
        "Start": start,
        "Finish": finish,
    }


def test_end_is_explicit_but_phase_dates_alone_are_not_closure():
    assert project_completion([event()], "AMK.004_CR", TODAY) is None
    closure = project_completion([event(marker="END")], "AMK.004_CR", TODAY)
    assert closure == {
        "closed": True,
        "date": "2026-10-20",
        "source": "Historico_Proyectos",
        "evidence": "END",
    }
    assert (
        project_completion([event(marker="END")], "AMK.004_S1", TODAY) is None
    )
    assert (
        project_completion(
            [event(marker="END", finish="2026-11-25")], "AMK.004_CR", TODAY
        )
        is None
    )
    assert (
        project_completion(
            [event(marker="END", finish="2026-11-27")], "AMK.004_CR", TODAY
        )
        is None
    )
    assert (
        project_completion(
            [event(marker="END", status="Deployment EST")], "AMK.004_CR", TODAY
        )
        is None
    )


def test_reopening_and_active_suspension_do_not_show_finalized():
    closed = event(marker="END")
    assert (
        project_completion(
            [closed, event(start="2026-11-01", finish="")], "AMK.004_CR", TODAY
        )
        is None
    )
    assert (
        project_completion(
            [closed, event(status="Suspendido", start="2026-11-01", finish="")],
            "AMK.004_CR",
            TODAY,
        )
        is None
    )
    assert (
        project_completion([event(status="Completed")], "AMK.004_CR", TODAY)[
            "evidence"
        ]
        == "Completed"
    )


def test_closed_status_wins_over_current_azure_calendar():
    sources = ExecutiveSources(
        project_rows=[
            {
                "ID_Proyecto": "AMK.004_CR",
                "Servicio": "RaaS",
                "Estado": "Deployment",
                "Budget_Hrs": 61,
            }
        ],
        project_values=[],
        history_rows=[event(marker="END")],
        history_values=[],
        portfolio_entries=[],
        detail={"filas": [], "totales": {}},
        risk_rows=[],
        pending_rows=[],
        current_schedule={
            "start": "2026-05-07",
            "finish": "2026-11-27",
            "current_stage": "Deployment",
            "available": True,
        },
    )
    result = build_executive_dashboard(
        "AMK.004_CR", sources, datetime(2026, 11, 25, 12)
    )
    assert result["cerrado"]
    assert result["proyecto"]["estadoGeneral"] == "FINALIZADO"
    assert result["proyecto"]["nivelRiesgoFecha"] == "No aplica"
    assert result["finalizacion"]["date"] == "2026-10-20"
    assert result["proyecto"]["calendarioActual"]["finish"] == "2026-11-27"


def test_open_azure_epics_override_completed_in_history():
    sources = ExecutiveSources(
        project_rows=[
            {
                "ID_Proyecto": "AMK.009_S3",
                "Servicio": "RaaS",
                "Estado": "Completed",
                "Budget_Hrs": 180,
            }
        ],
        project_values=[],
        history_rows=[
            event(pid="AMK.009_S3", status="Completed", finish="2026-11-09")
        ],
        history_values=[],
        portfolio_entries=[],
        detail={"filas": [], "totales": {}},
        risk_rows=[],
        pending_rows=[],
        azure_closure={
            "available": True,
            "closed": False,
            "status": "Development",
            "source": "Azure Epics",
        },
    )
    result = build_executive_dashboard(
        "AMK.009_S3", sources, datetime(2026, 11, 25, 12)
    )
    assert not result.get("cerrado")
    assert not result.get("finalizacion")
    assert result["proyecto"]["estadoGeneral"] != "FINALIZADO"
    assert result["proyecto"]["cierreAzure"]["status"] == "Development"
    sources.azure_closure = {
        "available": True,
        "closed": True,
        "status": "Completed",
        "source": "Azure Epics",
    }
    result = build_executive_dashboard(
        "AMK.009_S3", sources, datetime(2026, 11, 25, 12)
    )
    assert result["cerrado"]
    assert result["finalizacion"]["source"] == "Azure Epics"
    assert result["finalizacion"]["date"] is None


def test_azure_closure_date_is_returned_to_the_project():
    sources = ExecutiveSources(
        project_rows=[
            {"ID_Proyecto": "P_S1", "Servicio": "RaaS", "Budget_Hrs": 1}
        ],
        project_values=[],
        history_rows=[],
        history_values=[],
        portfolio_entries=[],
        detail={"filas": [], "totales": {}},
        risk_rows=[],
        pending_rows=[],
        azure_closure={
            "closed": True,
            "available": True,
            "status": "Completed",
            "date": "2026-11-09",
        },
    )
    result = build_executive_dashboard("P_S1", sources, datetime(2026, 11, 25))
    assert result["finalizacion"]["date"] == "2026-11-09"

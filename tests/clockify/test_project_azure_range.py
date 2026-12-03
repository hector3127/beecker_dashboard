"""El resumen de inversiones usa el rango exacto publicado de Azure."""

from datetime import date
from unittest.mock import Mock, patch

import pytest

from apps.clockify.exceptions import ClockifyProjectError
from apps.clockify.project_rpc import hours_loader
from apps.clockify.services.date_ranges import ProjectDateRange


def test_investment_hours_use_azure_without_history():
    loader = Mock()
    row = {"Fecha_Inicio": "2026-11-17", "Fecha_Fin_Estimada": "2026-12-23"}
    with (
        patch(
            "apps.ejecutivo.services.summary_project.summary_project_row",
            return_value=row,
        ),
        patch(
            "apps.clockify.project_rpc.build_clockify_loader",
            return_value=loader,
        ),
    ):
        result = hours_loader(Mock())("AMK.008_S5")
    loader.load_project_hours.assert_called_once_with(
        "AMK.008_S5",
        ProjectDateRange(
            date(2026, 11, 17), date(2026, 12, 23), "Azure Iterations"
        ),
    )
    assert result is loader.load_project_hours.return_value


def test_azure_block_without_dates_does_not_use_stale_sheets():
    loader = Mock()
    with (
        patch(
            "apps.ejecutivo.services.summary_project.summary_project_row",
            return_value={},
        ),
        patch(
            "apps.clockify.project_rpc.build_clockify_loader",
            return_value=loader,
        ),
        pytest.raises(ClockifyProjectError, match="Azure"),
    ):
        hours_loader(Mock())("AMK.008_S5")
    loader.load_project_hours.assert_not_called()

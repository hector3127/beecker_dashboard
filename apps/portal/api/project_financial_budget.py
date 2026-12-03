"""Read-only financial project budgets from the synchronized Finance source."""

from apps.access.checks import capability_permission
from apps.portal.api.operations import OperationsScreen
from apps.portal.services.project_financial_budget import read_budget


class ProjectFinancialBudgetView(OperationsScreen):
    """Read Finance budgets without manual writes or revenue substitution."""

    http_method_names = ["get", "head", "options"]
    permission_classes = [
        *OperationsScreen.permission_classes,
        capability_permission("view_costs"),
    ]

    def get(self, request, project_id):
        """Use only the synchronized source; do not download or publish data."""
        return self.body(read_budget(project_id))

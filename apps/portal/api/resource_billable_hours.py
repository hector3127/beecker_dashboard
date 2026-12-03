"""Desglose de registros facturables de una persona en un mes."""

from rest_framework.exceptions import ParseError

from apps.portal.api.capacity_daily import _month
from apps.portal.api.operations import OperationsScreen
from apps.portal.services.resource_billable_hours import records
from apps.portal.services.resource_hours_detail import matrix_detail


class ResourceBillableRecordsView(OperationsScreen):
    """Lectura de horas; conserva acceso de Operativa a todo el portafolio."""

    def get(self, request):
        """Valida persona y mes sin confundir fuente ausente con cero."""
        month = _month(request)
        person = request.query_params.get("persona", "").strip()
        if not person or len(person) > 300:
            raise ParseError("Selecciona una persona válida.")
        try:
            complete = request.query_params.get("completo") == "1"
            rows = records(month, person, billable_only=not complete)
        except ValueError:
            raise ParseError("Selecciona un mes válido.") from None
        return self.body(
            {
                "month": month,
                "person": person,
                "available": rows is not None,
                "rows": rows or [],
                "total": round(sum(r["hours"] for r in rows), 2)
                if rows is not None
                else None,
                **(
                    matrix_detail(month, person, rows)
                    if complete and rows is not None
                    else {}
                ),
            }
        )

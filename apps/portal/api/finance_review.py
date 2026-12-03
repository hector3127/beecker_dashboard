"""Notes and validations for a visible opportunity's exact cost evidence."""

from typing import Any

from rest_framework.exceptions import NotFound, ParseError
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.checks import capability_permission, scope_for
from apps.portal.models import FinancialReview
from apps.portal.services.executive_period import applied, bounds, parse
from apps.portal.services.finance_review import evidence_key, may_review
from apps.portal.services.margins_screen import load_margins


class FinanceReviewPermission(BasePermission):
    """Use the shared portal access mode for local and deployed reviews."""

    def has_permission(self, request: Request, view: Any) -> bool:
        """Keep other portal access policies unchanged."""
        return may_review(request)


class FinanceReviewView(APIView):
    """Append-only reviews; validating an exception never invents costs."""

    permission_classes = [
        *APIView.permission_classes,
        capability_permission("view_costs"),
        capability_permission("review_finance"),
        FinanceReviewPermission,
    ]

    def context(self, request: Request) -> tuple[Any, ...]:
        """Find the project within an authorized opportunity and period."""
        query = request.query_params
        account = query.get("nombre", "").strip()
        scope = scope_for(request)
        if not account or not scope.allows_account(account):
            raise NotFound("No existe esa cuenta.")
        try:
            period = parse(query) if "periodo" in query else None
        except (ValueError, TypeError, OverflowError) as error:
            raise ParseError(str(error)) from error
        with applied(period):
            data = load_margins(account, scope)
            start, end = bounds()
        for opportunity in data["opportunities"]:
            if opportunity["account"] != account or opportunity[
                "name"
            ] != query.get("oportunidad", ""):
                continue
            for project in opportunity["projects"]:
                if project["id"] == query.get("id"):
                    values = dict(
                        account=account,
                        project=project["id"],
                        opportunity=opportunity["name"],
                        start=start,
                        end=end,
                    )
                    return values, evidence_key(project)
        raise NotFound("No existe ese proyecto en la oportunidad.")

    def get(self, request: Request) -> Response:
        """Return history with current evidence explicitly identified."""
        values, key = self.context(request)
        rows = FinancialReview.objects.filter(**values).order_by(
            "-recorded_at", "-pk"
        )
        history = [
            {
                "id": r.pk,
                "status": r.status,
                "note": r.note,
                "actor": r.actor,
                "recorded_at": r.recorded_at.isoformat(),
                "current": r.evidence_key == key,
            }
            for r in rows[:50]
        ]
        return Response(
            {
                "data": {
                    "history": history,
                    "current": next((r for r in history if r["current"]), None),
                },
                "meta": {},
            }
        )

    def post(self, request: Request) -> Response:
        """Save an attributed note for an authorized project."""
        values, key = self.context(request)
        body = request.data
        if not isinstance(body, dict):
            raise ParseError("La revisión debe ser un objeto JSON.")
        raw_note = body.get("note", "")
        if not isinstance(raw_note, str):
            raise ParseError("La nota debe ser texto.")
        note = raw_note.strip()
        status = body.get("status")
        if (
            not isinstance(status, str)
            or status not in {"pending", "validated"}
            or not note
            or len(note) > 2000
        ):
            raise ParseError(
                "Elige un estado y escribe una nota de hasta 2,000 caracteres."
            )
        actor = (
            f"user:{request.user.pk}"
            if request.user.is_authenticated
            else "local:access-not-enforced"
        )
        row = FinancialReview.objects.create(
            **values, evidence_key=key, status=status, note=note, actor=actor
        )
        return Response(
            {
                "data": {"id": row.pk, "status": row.status, "note": row.note},
                "meta": {},
            },
            status=201,
        )

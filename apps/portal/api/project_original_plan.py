"""Captura local del plan original con permisos de edición y CSRF."""

from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers
from rest_framework.views import APIView

from apps.access.checks import capability_permission
from apps.portal.api.errors import error_response
from apps.portal.api.operations import OperationsScreen
from apps.portal.models import ProjectOriginalPlan
from apps.portal.services.project_original_plan import read_original_plan


class OriginalStageInput(serializers.Serializer):
    """Una fase del plan aprobado."""

    name = serializers.ChoiceField(
        choices=["Discovery", "Development", "Deployment"]
    )
    start = serializers.DateField()
    finish = serializers.DateField()

    def validate(self, attrs):
        """Cada fase necesita un intervalo válido."""
        if attrs["start"] > attrs["finish"]:
            raise serializers.ValidationError(
                "El fin debe ser igual o posterior al inicio."
            )
        return attrs


class OriginalPlanInput(serializers.Serializer):
    """Fechas aprobadas y revisión que la persona está editando."""

    stages = OriginalStageInput(many=True, min_length=3, max_length=3)
    reason = serializers.CharField(
        required=False, allow_blank=True, max_length=500
    )
    revision = serializers.IntegerField(min_value=0)

    def validate(self, attrs):
        """Evita rangos invertidos y cambios sin motivo."""
        if {row["name"] for row in attrs["stages"]} != {
            "Discovery",
            "Development",
            "Deployment",
        }:
            raise serializers.ValidationError(
                "Registra las tres fases sin repetirlas."
            )
        if attrs["revision"] and not attrs.get("reason", "").strip():
            raise serializers.ValidationError("Indica el motivo del cambio.")
        return attrs


class ProjectOriginalPlanView(OperationsScreen):
    """Consulta del plan y su historial con permisos de Operativa."""

    def get(self, request, project_id):
        """Devuelve sólo el plan del bloque solicitado."""
        return self.body(
            {"planOriginal": read_original_plan(project_id, history=True)}
        )


@method_decorator(csrf_protect, name="dispatch")
class ProjectOriginalPlanWriteView(OperationsScreen):
    """Versiones nuevas; las previas permanecen intactas."""

    permission_classes = [
        *APIView.permission_classes,
        capability_permission("edit_operations", whole_portfolio=True),
    ]

    def post(self, request, project_id):
        """Guarda fechas sin escribir en Azure ni Sheets."""
        serializer = OriginalPlanInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        phases = {row["name"]: row for row in data["stages"]}
        key = project_id.strip().upper()
        try:
            with transaction.atomic():
                latest = (
                    ProjectOriginalPlan.objects.select_for_update()
                    .filter(project_id=key)
                    .order_by("-revision")
                    .first()
                )
                if data["revision"] != (latest.revision if latest else 0):
                    return error_response(
                        409,
                        "conflict",
                        "El plan cambió. Cierra y vuelve a abrir "
                        "para consultar la versión actual.",
                    )
                ProjectOriginalPlan.objects.create(
                    project_id=key,
                    revision=data["revision"] + 1,
                    start=phases["Discovery"]["start"],
                    finish=phases["Deployment"]["finish"],
                    stages=[
                        {
                            "name": name,
                            "start": phases[name]["start"].isoformat(),
                            "finish": phases[name]["finish"].isoformat(),
                        }
                        for name in ("Discovery", "Development", "Deployment")
                    ],
                    reason=data.get("reason", ""),
                    actor=request.user.get_username()
                    if request.user.is_authenticated
                    else "Sesión local",
                )
        except IntegrityError:
            return error_response(
                409,
                "conflict",
                "El plan cambió. Vuelve a abrirlo antes de guardar.",
            )
        return self.body(
            {"planOriginal": read_original_plan(key, history=True)}
        )

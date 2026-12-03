"""Adaptador al contrato ai_hub.llm existente en Genesis."""

from importlib import import_module

from core.integrations.ai_client import (
    AiConnectionError,
    AiResponse,
    JsonObject,
    normalized_response,
    text_content,
)


class GenesisAiClient:
    """Delega texto al proveedor Gemini y a la observabilidad de Genesis."""

    def create_message(self, payload: JsonObject) -> AiResponse:
        """Genera mediante Solicitud y ProveedorLLM del proceso Genesis."""
        registry = import_module("ai_hub.llm.registro")
        types = import_module("ai_hub.llm.tipos")
        errors = import_module("ai_hub.llm.errores")
        metrics = import_module("ai_hub.observabilidad")
        try:
            provider = registry.proveedor_activo()
        except errors.ErrorProveedor:
            raise AiConnectionError(
                "Revisa la configuracion Gemini de Genesis.",
            ) from None
        if provider.nombre != "gemini":
            raise AiConnectionError(
                "El dashboard requiere LLM_PROVIDER=gemini."
            )
        messages = payload.get("messages") or []
        if len(messages) != 1 or messages[0].get("role") != "user":
            raise AiConnectionError(
                "El asistente requiere una solicitud de usuario."
            )
        role = types.Rol.ANALISIS
        request = types.Solicitud(
            rol=role,
            sistema=[
                types.BloqueTexto(text)
                for text in text_content(payload.get("system", ""))
            ],
            contenido=[
                types.BloqueTexto(text)
                for text in text_content(messages[0]["content"])
            ],
            max_tokens=int(payload.get("max_tokens", 4096)),
            nivel_servicio=registry.nivel_servicio_vigente(role),
        )
        try:
            with metrics.medir_operacion(
                "dashboard_management.ia", proveedor="gemini"
            ):
                result = provider.generar(request)
        except errors.ErrorProveedor:
            raise AiConnectionError(
                "No se pudo completar la consulta Gemini en Genesis."
            ) from None
        if result.error:
            raise AiConnectionError(
                "Gemini no completo la consulta en Genesis."
            )
        return normalized_response(
            result.texto,
            result.modelo,
            result.tokens_entrada,
            result.tokens_salida,
            thinking_tokens=result.tokens_pensamiento,
            incomplete=result.incompleta,
        )

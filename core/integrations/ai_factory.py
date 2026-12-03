"""Seleccion central de Gemini local o de la puerta compartida de Genesis."""

import os
from importlib import import_module

from django.conf import settings

from core.integrations.ai_client import AiClient, AiConnectionError
from core.integrations.gemini_client import DEFAULT_MODEL, GeminiClient


def configured_model() -> str:
    """Modelo de Gemini; en Genesis manda su registro por rol."""
    if getattr(settings, "DASHBOARD_AI_BACKEND", "gemini") == "genesis":
        try:
            registry = import_module("ai_hub.llm.registro")
            types = import_module("ai_hub.llm.tipos")
        except ModuleNotFoundError:
            raise AiConnectionError(
                "El backend genesis requiere ejecutarse dentro de Genesis.",
            ) from None
        return str(registry.modelos_vigentes("gemini")[types.Rol.ANALISIS])
    return str(getattr(settings, "GEMINI_MODEL", "") or DEFAULT_MODEL)


def api_key() -> str:
    """Clave configurada en el servidor, nunca en el navegador."""
    if getattr(settings, "DASHBOARD_AI_BACKEND", "gemini") == "genesis":
        return os.environ.get("GEMINI_API_KEY", "").strip()
    return str(getattr(settings, "GEMINI_API_KEY", "") or "")


def build_ai_client() -> AiClient:
    """Construye solo el backend configurado, sin respaldo a otro proveedor."""
    backend = getattr(settings, "DASHBOARD_AI_BACKEND", "gemini")
    if backend == "gemini":
        return GeminiClient(api_key())
    if backend == "genesis":
        from core.integrations.genesis_ai_client import GenesisAiClient

        return GenesisAiClient()
    raise AiConnectionError("DASHBOARD_AI_BACKEND debe ser gemini o genesis.")

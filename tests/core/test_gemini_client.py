import json
from contextlib import nullcontext
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from core.integrations.ai_client import AiConnectionError, text_blocks
from core.integrations.ai_factory import (
    api_key,
    build_ai_client,
    configured_model,
)
from core.integrations.gemini_client import GeminiClient
from core.integrations.genesis_ai_client import GenesisAiClient


def session_for(data, status=200):
    session = Mock()
    session.post.return_value = SimpleNamespace(
        status_code=status, text=json.dumps(data)
    )
    return session


def request_payload():
    return {
        "model": "gemini-3.8-flash",
        "max_tokens": 1800,
        "temperature": 0,
        "system": "Usa solo los hechos.",
        "messages": [{"role": "user", "content": "Resume el proyecto."}],
    }


def answer(reason="STOP"):
    return {
        "candidates": [
            {
                "finishReason": reason,
                "content": {
                    "parts": [
                        {"thought": True, "text": "privado"},
                        {"text": "respuesta"},
                    ]
                },
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 50,
            "candidatesTokenCount": 12,
            "thoughtsTokenCount": 8,
        },
        "modelVersion": "gemini-3.8-flash",
    }


def test_gemini_translates_contract_without_leaking_thoughts():
    session = session_for(answer())
    result = GeminiClient("secret", session).create_message(request_payload())
    args, kwargs = session.post.call_args
    assert args == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
    )
    assert kwargs["headers"] == {"x-goog-api-key": "secret"}
    assert kwargs["allow_redirects"] is False
    assert kwargs["timeout"] == 55
    assert kwargs["json"] == {
        "contents": [
            {"role": "user", "parts": [{"text": "Resume el proyecto."}]}
        ],
        "generationConfig": {"maxOutputTokens": 1800},
        "systemInstruction": {"parts": [{"text": "Usa solo los hechos."}]},
    }
    data = result.json()
    assert text_blocks(data) == ["respuesta"]
    assert data["usage"] == {
        "input_tokens": 50,
        "output_tokens": 12,
        "thinking_tokens": 8,
        "cost_usd": None,
    }
    assert data["provider"] == "gemini"
    assert "privado" not in result.body


def test_gemini_preserves_conversation_roles_and_system_blocks():
    session = session_for(answer())
    payload = request_payload()
    payload["system"] = [{"type": "text", "text": "regla"}]
    payload["messages"].insert(0, {"role": "assistant", "content": "anterior"})
    GeminiClient("secret", session).create_message(payload)
    sent = session.post.call_args.kwargs["json"]
    assert sent["contents"][0] == {
        "role": "model",
        "parts": [{"text": "anterior"}],
    }
    assert sent["systemInstruction"] == {"parts": [{"text": "regla"}]}


@pytest.mark.parametrize("reason", ["SAFETY", "RECITATION", "OTHER", None])
def test_blocked_or_unfinished_answers_are_not_success(reason):
    with pytest.raises(AiConnectionError):
        GeminiClient("secret", session_for(answer(reason))).create_message(
            request_payload()
        )


def test_max_tokens_is_propagated_to_existing_truncation_checks():
    data = (
        GeminiClient("secret", session_for(answer("MAX_TOKENS")))
        .create_message(request_payload())
        .json()
    )
    assert data["stop_reason"] == "max_tokens"


@pytest.mark.parametrize("status", [400, 401, 403, 429, 500, 302])
def test_http_errors_do_not_echo_keys_or_project_context(status):
    result = GeminiClient(
        "secret", session_for({"error": "secret context"}, status)
    ).create_message(request_payload())
    assert result.status_code == status
    assert "secret" not in result.body
    assert "context" not in result.body


def test_network_error_is_safe_and_never_retries_another_provider():
    session = Mock()
    session.post.side_effect = requests.ConnectionError("secret")
    with pytest.raises(AiConnectionError) as exc:
        GeminiClient("secret", session).create_message(request_payload())
    assert "secret" not in str(exc.value)
    assert session.post.call_count == 1


@pytest.mark.parametrize(
    "model", ["claude-haiku", "../gemini-test", "gemini-test?key=oops"]
)
def test_only_gemini_model_names_can_reach_the_transport(model):
    session = Mock()
    with pytest.raises(AiConnectionError):
        GeminiClient("secret", session).create_message(
            {**request_payload(), "model": model}
        )
    session.post.assert_not_called()


def test_factory_uses_gemini_key_and_ignores_previous_anthropic_configuration(
    settings,
):
    settings.DASHBOARD_AI_BACKEND = "gemini"
    settings.GEMINI_API_KEY = "google-secret"
    settings.GEMINI_MODEL = "gemini-test"
    settings.ANTHROPIC_API_KEY = "old-secret"
    client = build_ai_client()
    assert isinstance(client, GeminiClient)
    assert client._api_key == "google-secret"
    assert configured_model() == "gemini-test"


def test_genesis_uses_the_same_environment_key_as_its_shared_provider(
    settings,
    monkeypatch,
):
    settings.DASHBOARD_AI_BACKEND = "genesis"
    settings.GEMINI_API_KEY = "unused-local-setting"
    monkeypatch.setenv("GEMINI_API_KEY", "shared-genesis-key")
    assert api_key() == "shared-genesis-key"


def test_default_assistant_factories_select_gemini(settings, monkeypatch):
    from apps.aer import ai_rpc as aer_rpc
    from apps.daily import ai_rpc as daily_rpc
    from tests.fakes import InMemorySheetRepository

    settings.DASHBOARD_AI_BACKEND = "gemini"
    settings.GEMINI_API_KEY = "google-test"
    settings.GEMINI_MODEL = "gemini-configured"
    monkeypatch.setattr(
        aer_rpc,
        "build_sheet_repository",
        lambda: InMemorySheetRepository({}),
    )
    for context in (daily_rpc.build_claude(), aer_rpc.build_context(False)):
        assert context.model == "gemini-configured"
        assert context.api_key == "google-test"
        assert isinstance(context.build_client(), GeminiClient)


@dataclass
class Request:
    rol: str
    sistema: list
    contenido: list
    max_tokens: int
    nivel_servicio: str


def test_genesis_adapter_calls_shared_gateway_and_uses_its_model(
    monkeypatch, settings
):
    provider = Mock(nombre="gemini")
    provider.nombre = "gemini"
    provider.generar.return_value = SimpleNamespace(
        texto="resultado",
        modelo="gemini-central",
        tokens_entrada=9,
        tokens_salida=3,
        tokens_pensamiento=2,
        incompleta=False,
        error=None,
    )
    modules = {
        "ai_hub.llm.registro": SimpleNamespace(
            proveedor_activo=lambda: provider,
            modelos_vigentes=lambda name: {"analisis": "gemini-central"},
            nivel_servicio_vigente=lambda role: "standard",
        ),
        "ai_hub.llm.tipos": SimpleNamespace(
            Rol=SimpleNamespace(ANALISIS="analisis"),
            BloqueTexto=lambda text: SimpleNamespace(texto=text),
            Solicitud=Request,
        ),
        "ai_hub.llm.errores": SimpleNamespace(ErrorProveedor=RuntimeError),
        "ai_hub.observabilidad": SimpleNamespace(
            medir_operacion=lambda *args, **kwargs: nullcontext()
        ),
    }
    monkeypatch.setattr(
        "core.integrations.genesis_ai_client.import_module", modules.__getitem__
    )
    monkeypatch.setattr(
        "core.integrations.ai_factory.import_module", modules.__getitem__
    )
    settings.DASHBOARD_AI_BACKEND = "genesis"
    assert isinstance(build_ai_client(), GenesisAiClient)
    assert configured_model() == "gemini-central"
    data = build_ai_client().create_message(request_payload()).json()
    request = provider.generar.call_args.args[0]
    assert request.rol == "analisis"
    assert request.sistema[0].texto == "Usa solo los hechos."
    assert request.contenido[0].texto == "Resume el proyecto."
    assert data["model"] == "gemini-central"
    assert text_blocks(data) == ["resultado"]
    provider.nombre = "anthropic"
    with pytest.raises(AiConnectionError, match="LLM_PROVIDER=gemini"):
        build_ai_client().create_message(request_payload())
    assert provider.generar.call_count == 1

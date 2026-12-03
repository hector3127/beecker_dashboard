"""Transporte Gemini para la ejecucion independiente del dashboard."""

import json
import re
from urllib.parse import quote

import requests

from core.integrations.ai_client import (
    AiConnectionError,
    AiResponse,
    JsonObject,
    normalized_response,
    text_content,
)

DEFAULT_MODEL = "gemini-3.8-flash"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/"
REQUEST_TIMEOUT_SECONDS = 55


class GeminiClient:
    """Envia texto a Gemini; la clave viaja solo en la cabecera del servidor."""

    def __init__(
        self,
        api_key: str,
        session: requests.Session | None = None,
    ) -> None:
        self._api_key = api_key
        self._session = session or requests.Session()

    def create_message(self, payload: JsonObject) -> AiResponse:
        """Traduce los mensajes del asistente a generateContent."""
        model = str(payload.get("model") or DEFAULT_MODEL)
        if not re.fullmatch(r"gemini-[A-Za-z0-9.\-]+", model):
            raise AiConnectionError("Configura un modelo Gemini valido.")
        if not self._api_key:
            raise AiConnectionError("Configura GEMINI_API_KEY en el servidor.")
        contents = []
        for message in payload.get("messages", []):
            role = message.get("role")
            if role not in ("user", "assistant"):
                raise AiConnectionError("Rol de mensaje no admitido.")
            contents.append(
                {
                    "role": "model" if role == "assistant" else "user",
                    "parts": [
                        {"text": text}
                        for text in text_content(message["content"])
                    ],
                }
            )
        body: JsonObject = {
            "contents": contents,
            "generationConfig": {
                "maxOutputTokens": int(payload.get("max_tokens", 4096))
            },
        }
        if payload.get("system"):
            body["systemInstruction"] = {
                "parts": [
                    {"text": text} for text in text_content(payload["system"])
                ],
            }
        try:
            response = self._session.post(
                f"{API_URL}{quote(model, safe='')}:generateContent",
                json=body,
                headers={"x-goog-api-key": self._api_key},
                timeout=REQUEST_TIMEOUT_SECONDS,
                allow_redirects=False,
            )
        except requests.RequestException as error:
            raise AiConnectionError(
                f"No se pudo conectar con Gemini: {type(error).__name__}",
            ) from None
        if response.status_code >= 300:
            return AiResponse(
                response.status_code,
                json.dumps(
                    {
                        "error": {
                            "message": f"Gemini HTTP {response.status_code}."
                        },
                    }
                ),
            )
        try:
            data = json.loads(response.text)
            candidates = data.get("candidates") or []
            candidate = candidates[0] if candidates else {}
            reason = candidate.get("finishReason")
            if reason not in ("STOP", "MAX_TOKENS"):
                raise AiConnectionError(
                    "Gemini no completo la respuesta. "
                    "Revisa la solicitud o reintenta.",
                )
            parts = candidate.get("content", {}).get("parts", [])
            text = "\n".join(
                part["text"]
                for part in parts
                if isinstance(part.get("text"), str) and not part.get("thought")
            )
            usage = data.get("usageMetadata") or {}
            return normalized_response(
                text,
                data.get("modelVersion") or model,
                int(usage.get("promptTokenCount") or 0),
                int(usage.get("candidatesTokenCount") or 0),
                thinking_tokens=int(usage.get("thoughtsTokenCount") or 0),
                incomplete=reason == "MAX_TOKENS",
            )
        except (ValueError, AttributeError, TypeError, KeyError):
            raise AiConnectionError(
                "Gemini devolvio una respuesta no valida."
            ) from None

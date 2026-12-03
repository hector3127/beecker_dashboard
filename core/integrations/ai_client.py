"""Contrato de texto compartido por los asistentes del dashboard."""

import json
from dataclasses import dataclass
from typing import Any, Protocol

from core.exceptions import DashboardError

JsonObject = dict[str, Any]


class AiConnectionError(DashboardError):
    """Fallo controlado del proveedor, sin credenciales ni contexto."""

    code = "ERR_AI_CONNECTION"
    expose_detail = True


@dataclass(frozen=True, slots=True)
class AiResponse:
    """Respuesta normalizada para los analizadores existentes."""

    status_code: int
    body: str

    def json(self) -> JsonObject:
        """Devuelve el objeto publico de la respuesta."""
        data = json.loads(self.body)
        return data if isinstance(data, dict) else {}


class AiClient(Protocol):
    """Generacion de texto sin dependencia del transporte del proveedor."""

    def create_message(self, payload: JsonObject) -> AiResponse:
        """Genera una respuesta a partir del contexto y las instrucciones."""
        ...


def text_blocks(data: JsonObject) -> list[str]:
    """Texto publico de la respuesta; excluye razonamiento."""
    blocks = data.get("content")
    return [
        str(block.get("text") or "")
        for block in (blocks if isinstance(blocks, list) else [])
        if isinstance(block, dict) and block.get("type") == "text"
    ]


def text_content(value: Any) -> list[str]:
    """Valida el contenido de texto que admiten los asistentes actuales."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(
        isinstance(item, dict) and item.get("type") == "text" for item in value
    ):
        return [str(item.get("text") or "") for item in value]
    raise AiConnectionError("El asistente solo admite contenido de texto.")


def normalized_response(
    text: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    *,
    thinking_tokens: int = 0,
    incomplete: bool = False,
) -> AiResponse:
    """Normaliza texto, uso y truncamiento sin estimar un precio."""
    return AiResponse(
        200,
        json.dumps(
            {
                "content": [{"type": "text", "text": text}],
                "model": model,
                "provider": "gemini",
                "stop_reason": "max_tokens" if incomplete else "end_turn",
                "usage": {
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "thinking_tokens": thinking_tokens,
                    "cost_usd": None,
                },
            }
        ),
    )

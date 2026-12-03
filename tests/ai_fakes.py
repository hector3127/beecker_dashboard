"""Reproduccion sin red de los contratos historicos de los asistentes."""

import json
import re

from core.integrations.ai_client import AiResponse


class RecordedAiClient:
    def __init__(self, api_key, session):
        self.api_key = api_key
        self.session = session

    def create_message(self, payload):
        result = self.session.post(
            "recorded://messages",
            json=payload,
            headers={"x-api-key": self.api_key},
            timeout=55,
        )
        return AiResponse(result.status_code, result.text)


def expected_with_gemini_metadata(value):
    """Adapta solo marca, modelo y precio retirado; conserva la referencia."""
    if isinstance(value, dict):
        result = {
            key: expected_with_gemini_metadata(item)
            for key, item in value.items()
        }
        if "entrada" in value and "salida" in value and "usd" in value:
            result["usd"] = None
        return result
    if isinstance(value, list):
        return [expected_with_gemini_metadata(item) for item in value]
    if isinstance(value, str):
        if value == "Claude Haiku 4.5":
            return "claude-haiku-4-5-20251001"
        if value.startswith('{"ok":'):
            return json.dumps(
                expected_with_gemini_metadata(json.loads(value)),
                ensure_ascii=False,
                separators=(",", ":"),
            )
        return re.sub(
            r"(?<![A-Za-z_])Claude(?![A-Za-z_])", "Gemini", value
        ).replace("ANTHROPIC_API_KEY", "GEMINI_API_KEY")
    return value

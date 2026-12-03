"""Nombres historicos de importacion; el transporte vigente es Gemini."""

from core.integrations.ai_client import (
    AiConnectionError as ClaudeConnectionError,
)
from core.integrations.ai_client import AiResponse as ClaudeResponse
from core.integrations.ai_client import text_blocks
from core.integrations.gemini_client import DEFAULT_MODEL
from core.integrations.gemini_client import GeminiClient as ClaudeClient

__all__ = [
    "ClaudeClient",
    "ClaudeConnectionError",
    "ClaudeResponse",
    "DEFAULT_MODEL",
    "text_blocks",
]

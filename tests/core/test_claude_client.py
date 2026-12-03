from unittest.mock import MagicMock

import pytest
import requests

from core.integrations.claude_client import (
    ClaudeClient,
    ClaudeConnectionError,
    text_blocks,
)


def test_legacy_import_sends_requests_to_gemini():
    session = MagicMock()
    session.post.return_value = MagicMock(
        status_code=200,
        text='{"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"ok"}]}}]}',
    )

    response = ClaudeClient("sk-test", session=session).create_message(
        {
            "model": "gemini-test",
            "messages": [{"role": "user", "content": "hola"}],
        },
    )

    kwargs = session.post.call_args.kwargs
    assert session.post.call_args.args == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-test:generateContent",
    )
    assert kwargs["headers"] == {"x-goog-api-key": "sk-test"}
    assert response.status_code == 200
    assert text_blocks(response.json()) == ["ok"]


def test_connection_error_does_not_expose_the_key():
    session = MagicMock()
    session.post.side_effect = requests.ConnectionError("sk-test leaked?")

    with pytest.raises(ClaudeConnectionError) as error:
        ClaudeClient("sk-test", session=session).create_message({})

    assert "sk-test" not in error.value.detail


def test_text_blocks_skips_thinking_blocks():
    data = {
        "content": [
            {"type": "thinking", "thinking": "..."},
            {"type": "text", "text": "hola"},
            "basura",
        ],
    }

    assert text_blocks(data) == ["hola"]
    assert text_blocks({"content": None}) == []

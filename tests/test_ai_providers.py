import json
from unittest.mock import patch

import pytest

from auralith.ai import (
    ChatMessage,
    OllamaProvider,
    ProviderError,
    ProviderRegistry,
)


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def test_chat_message_rejects_unknown_roles() -> None:
    with pytest.raises(ValueError):
        ChatMessage(role="tool", content="hello")


def test_registry_requires_explicit_provider_registration() -> None:
    registry = ProviderRegistry()
    provider = OllamaProvider()
    registry.register(provider)

    assert registry.get("ollama") is provider
    assert registry.provider_ids() == ("ollama",)

    with pytest.raises(ProviderError):
        registry.get("openai")


def test_ollama_lists_models_without_downloading_anything() -> None:
    provider = OllamaProvider()
    with patch("auralith.ai.ollama.urlopen", return_value=FakeResponse({
        "models": [{"name": "example:latest"}]
    })):
        models = provider.list_models()

    assert [model.identifier for model in models] == ["example:latest"]


def test_ollama_handles_empty_model_list_without_downloading() -> None:
    provider = OllamaProvider()
    with patch("auralith.ai.ollama.urlopen", return_value=FakeResponse({"models": []})):
        assert provider.list_models() == []


def test_ollama_chat_normalizes_response() -> None:
    provider = OllamaProvider()
    payload = {
        "model": "example:latest",
        "message": {"role": "assistant", "content": "Hello from a test."},
        "prompt_eval_count": 4,
        "eval_count": 5,
    }
    with patch("auralith.ai.ollama.urlopen", return_value=FakeResponse(payload)):
        response = provider.chat(
            "example:latest", [ChatMessage(role="user", content="Hello")]
        )

    assert response.content == "Hello from a test."
    assert response.provider == "ollama"
    assert response.prompt_tokens == 4
    assert response.completion_tokens == 5


def test_ollama_connection_failure_has_safe_error() -> None:
    from urllib.error import URLError

    provider = OllamaProvider()
    with (
        patch("auralith.ai.ollama.urlopen", side_effect=URLError("offline")),
        pytest.raises(ProviderError, match="Could not connect to Ollama"),
    ):
        provider.health_check()


def test_ollama_chat_requires_model_and_messages() -> None:
    provider = OllamaProvider()
    with pytest.raises(ValueError):
        provider.chat("", [ChatMessage(role="user", content="Hi")])
    with pytest.raises(ValueError):
        provider.chat("example:latest", [])

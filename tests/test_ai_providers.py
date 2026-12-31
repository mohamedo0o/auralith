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



class FakeStreamResponse:
    def __init__(self, updates: list[dict]):
        self.lines = [json.dumps(item).encode("utf-8") + b"\\n" for item in updates]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def readline(self):
        return self.lines.pop(0) if self.lines else b""


def test_ollama_pull_model_reports_progress_and_sends_explicit_request() -> None:
    provider = OllamaProvider()
    progress = []
    response = FakeStreamResponse([
        {"status": "pulling", "total": 100, "completed": 40},
        {"status": "success"},
    ])
    with patch("auralith.ai.ollama.urlopen", return_value=response) as mocked:
        provider.pull_model("example:latest", progress.append)

    request = mocked.call_args.args[0]
    assert request.full_url.endswith("/api/pull")
    assert json.loads(request.data) == {"name": "example:latest", "stream": True}
    assert progress == [
        {"status": "pulling", "total": 100, "completed": 40},
        {"status": "success"},
    ]


def test_ollama_pull_model_reports_server_error() -> None:
    provider = OllamaProvider()
    response = FakeStreamResponse([{"error": "model not found"}])
    with (
        patch("auralith.ai.ollama.urlopen", return_value=response),
        pytest.raises(ProviderError, match="model not found"),
    ):
        provider.pull_model("missing:model")


def test_ollama_pull_model_rejects_empty_name() -> None:
    with pytest.raises(ValueError):
        OllamaProvider().pull_model("  ")


def test_ollama_pull_model_detects_incomplete_stream() -> None:
    response = FakeStreamResponse([{"status": "pulling", "completed": 1}])
    with (
        patch("auralith.ai.ollama.urlopen", return_value=response),
        pytest.raises(ProviderError, match="before confirming success"),
    ):
        OllamaProvider().pull_model("example:latest")


def test_ollama_pull_model_honors_cancellation_between_updates() -> None:
    from threading import Event

    cancel = Event()
    cancel.set()
    response = FakeStreamResponse([{"status": "success"}])
    with (
        patch("auralith.ai.ollama.urlopen", return_value=response),
        pytest.raises(ProviderError, match="cancelled"),
    ):
        OllamaProvider().pull_model("example:latest", cancel_event=cancel)

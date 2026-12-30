from __future__ import annotations

from pathlib import Path

import pytest

from auralith.ai import ChatMessage, ChatResponse, ModelInfo, ProviderError
from auralith.ai.profile_runtime import OllamaProfileRuntime
from auralith.config import ConfigStore


class FakeOllama:
    provider_id = "ollama"
    base_url = "http://127.0.0.1:11434"

    def __init__(self) -> None:
        self.models = [ModelInfo(identifier="local-test:latest")]
        self.chat_models: list[str] = []

    def list_models(self) -> list[ModelInfo]:
        return list(self.models)

    def chat(self, model: str, messages: list[ChatMessage]) -> ChatResponse:
        self.chat_models.append(model)
        return ChatResponse(
            content="local response",
            model=model,
            provider=self.provider_id,
        )


@pytest.fixture
def runtime(tmp_path: Path) -> tuple[OllamaProfileRuntime, FakeOllama, ConfigStore]:
    provider = FakeOllama()
    store = ConfigStore(tmp_path / "config.json")
    return OllamaProfileRuntime(store, provider), provider, store


def test_create_profile_and_global_default_persist(runtime):
    service, provider, store = runtime
    profile = service.create_profile("Everyday local", "local-test:latest")
    service.set_global_default(profile.id)

    reloaded = OllamaProfileRuntime(store, provider)

    assert reloaded.config.global_default_profile_id == profile.id
    assert reloaded.config.profiles[0].model_id == "local-test:latest"
    assert reloaded.config.profiles[0].capability_verification is not None


def test_chat_routes_through_registry_and_exact_profile(runtime):
    service, provider, _store = runtime
    profile = service.create_profile("Test profile", "local-test:latest")

    outcome, response = service.route_chat(
        [ChatMessage(role="user", content="hello")],
        profile.id,
    )

    assert outcome.is_success
    assert outcome.profile is not None
    assert outcome.profile.id == profile.id
    assert response is not None
    assert response.content == "local response"
    assert provider.chat_models == ["local-test:latest"]


def test_missing_model_blocks_dispatch_without_fallback(runtime):
    service, provider, _store = runtime
    profile = service.create_profile("Test profile", "local-test:latest")
    provider.models.clear()

    outcome, response = service.route_chat(
        [ChatMessage(role="user", content="hello")],
        profile.id,
    )

    assert not outcome.is_success
    assert outcome.message == "The selected model is not installed in Ollama."
    assert response is None
    assert provider.chat_models == []


def test_create_profile_rejects_model_not_installed(runtime):
    service, _provider, _store = runtime

    with pytest.raises(ProviderError, match="no longer installed"):
        service.create_profile("Missing", "not-installed:latest")


def test_global_default_is_used_when_no_task_override(runtime):
    service, provider, _store = runtime
    service.create_profile("Default profile", "local-test:latest")
    default_id = service.config.profiles[0].id
    service.set_global_default(default_id)

    outcome, response = service.route_chat(
        [ChatMessage(role="user", content="hello")]
    )

    assert outcome.is_success
    assert outcome.profile is not None
    assert outcome.profile.id == default_id
    assert response is not None
    assert provider.chat_models == ["local-test:latest"]

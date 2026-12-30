"""Application service joining persisted profiles, routing, and local Ollama."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from auralith.ai import ChatMessage, ChatResponse, OllamaProvider, ProviderError, ProviderRegistry
from auralith.ai.base import AIProvider
from auralith.config import (
    Capability,
    CapabilityStatus,
    CapabilityVerification,
    ConfigStore,
    Profile,
    ProfileRouter,
    ProfileTemplateId,
    ProviderConnection,
    ProviderModelStatus,
    RoutingOutcome,
    TaskRequest,
    TaskType,
)


class _OllamaModelChecker:
    """Check the exact configured Ollama connection/model without sending prompts."""

    def __init__(self, provider: OllamaProvider) -> None:
        self._provider = provider

    def check_model(
        self, connection: ProviderConnection, model_id: str
    ) -> ProviderModelStatus:
        if connection.adapter_id != "ollama":
            return ProviderModelStatus(
                False, False, "The selected adapter is not supported here."
            )
        if connection.endpoint and connection.endpoint.rstrip("/") != self._provider.base_url:
            return ProviderModelStatus(
                False, False, "The configured Ollama endpoint does not match."
            )
        try:
            available = {model.identifier for model in self._provider.list_models()}
        except ProviderError:
            return ProviderModelStatus(False, False, "Could not reach the configured Ollama service.")
        return ProviderModelStatus(
            connection_reachable=True,
            model_available=model_id in available,
            detail=None if model_id in available else "The selected model is not installed in Ollama.",
        )


class OllamaProfileRuntime:
    """Persist and execute local Ollama profiles through the shared router/registry."""

    def __init__(self, store: ConfigStore, provider: OllamaProvider | None = None) -> None:
        self.store = store
        self.provider = provider or OllamaProvider()
        self.registry = ProviderRegistry()
        self.registry.register(self.provider)
        self.config = self.store.load()
        self.connection = self._ensure_connection()
        self.router = ProfileRouter(_OllamaModelChecker(self.provider))

    def _ensure_connection(self) -> ProviderConnection:
        matches = [
            item
            for item in self.config.provider_connections
            if item.adapter_id == self.provider.provider_id
            and (item.endpoint or self.provider.base_url) == self.provider.base_url
        ]
        if matches:
            return matches[0]
        connection = ProviderConnection(
            id=uuid4(),
            adapter_id=self.provider.provider_id,
            name="Local Ollama",
            endpoint=self.provider.base_url,
        )
        self.config.provider_connections.append(connection)
        self.store.save(self.config)
        return connection

    def refresh_models(self):
        """Return currently installed Ollama models; never downloads a model."""
        return self.provider.list_models()

    def create_profile(self, name: str, model_id: str) -> Profile:
        """Create a text profile only for a model currently listed by this connection."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Profile name cannot be empty.")
        available = {model.identifier for model in self.refresh_models()}
        if model_id not in available:
            raise ProviderError("The selected model is no longer installed in Ollama.")
        profile = Profile(
            id=uuid4(),
            name=clean_name,
            template_id=ProfileTemplateId.EVERYDAY_ASSISTANT,
            provider_connection_id=self.connection.id,
            model_id=model_id,
            required_capabilities=[Capability.TEXT],
            # OllamaProvider implements the text-chat adapter contract. This
            # records that adapter-guaranteed capability for this exact model.
            capability_verification=CapabilityVerification(
                provider_connection_id=self.connection.id,
                model_id=model_id,
                verified_at=datetime.now(UTC),
                capabilities={Capability.TEXT: CapabilityStatus.SUPPORTED},
            ),
        )
        self.config.profiles.append(profile)
        self.store.save(self.config)
        return profile

    def set_global_default(self, profile_id: UUID) -> None:
        if not any(item.id == profile_id and item.enabled for item in self.config.profiles):
            raise ValueError("Choose an enabled profile before setting the global default.")
        self.config.global_default_profile_id = profile_id
        self.store.save(self.config)

    def route_chat(
        self, messages: list[ChatMessage], profile_id: UUID | None = None
    ) -> tuple[RoutingOutcome, ChatResponse | None]:
        """Route a chat task and dispatch only through the exact selected connection."""
        outcome = self.router.route(
            self.config,
            TaskRequest(
                task_type=TaskType.GENERAL_CHAT.value,
                explicit_profile_id=profile_id,
            ),
        )
        if not outcome.is_success:
            return outcome, None
        assert outcome.profile is not None
        assert outcome.connection is not None
        provider: AIProvider = self.registry.get(outcome.connection.adapter_id)
        response = provider.chat(outcome.profile.model_id, messages)
        return outcome, response

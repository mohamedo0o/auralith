"""Small provider registry with no implicit fallback behavior."""

from __future__ import annotations

from auralith.ai.base import AIProvider, ProviderError


class ProviderRegistry:
    """Register and retrieve adapters by their stable provider ID."""

    def __init__(self) -> None:
        self._providers: dict[str, AIProvider] = {}

    def register(self, provider: AIProvider) -> None:
        provider_id = provider.provider_id.strip()
        if not provider_id:
            raise ValueError("Provider ID cannot be empty.")
        if provider_id in self._providers:
            raise ValueError(f"Provider already registered: {provider_id}")
        self._providers[provider_id] = provider

    def get(self, provider_id: str) -> AIProvider:
        try:
            return self._providers[provider_id]
        except KeyError as exc:
            raise ProviderError(f"Provider is not configured: {provider_id}") from exc

    def provider_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))

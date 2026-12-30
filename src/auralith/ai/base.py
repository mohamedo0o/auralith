"""Provider-neutral data types and errors."""

from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Sequence
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """A single message in a model conversation."""

    role: str
    content: str

    def __post_init__(self) -> None:
        if self.role not in {"system", "user", "assistant"}:
            raise ValueError(f"Unsupported chat role: {self.role}")
        if not self.content.strip():
            raise ValueError("Chat message content cannot be empty.")


@dataclass(frozen=True, slots=True)
class ModelCapabilities:
    """Features a provider adapter has verified for a model."""

    text: bool = True
    vision: bool = False
    tool_calling: bool = False
    structured_output: bool = False
    streaming: bool = False


@dataclass(frozen=True, slots=True)
class ModelInfo:
    """Model metadata returned by a provider."""

    identifier: str
    display_name: str | None = None
    capabilities: ModelCapabilities = field(default_factory=ModelCapabilities)


@dataclass(frozen=True, slots=True)
class ChatResponse:
    """Normalized response from a model provider."""

    content: str
    model: str
    provider: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class ProviderError(RuntimeError):
    """A safe, provider-neutral error suitable for displaying to users."""


class AIProvider(Protocol):
    """Contract implemented by local and cloud model adapters."""

    provider_id: str

    def list_models(self) -> list[ModelInfo]:
        """Return models discoverable from this provider."""

    def chat(
        self, model: str, messages: Sequence[ChatMessage]
    ) -> ChatResponse:
        """Send a non-streaming chat request to the selected model."""

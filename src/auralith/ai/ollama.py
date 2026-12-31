"""Ollama adapter using its local HTTP API."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from threading import Event
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from auralith.ai.base import (
    ChatMessage,
    ChatResponse,
    ModelInfo,
    ProviderError,
)


class OllamaProvider:
    """Connect to an Ollama server without requiring a model during setup."""

    provider_id = "ollama"

    def __init__(
        self, base_url: str = "http://127.0.0.1:11434", timeout: float = 30.0
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="GET" if data is None else "POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise ProviderError(
                f"Ollama returned HTTP {exc.code}. Check the local service and try again."
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ProviderError(
                "Could not connect to Ollama. Check that Ollama is running."
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderError("Ollama returned an invalid response.") from exc

        if not isinstance(result, dict):
            raise ProviderError("Ollama returned an unexpected response format.")
        return result

    def health_check(self) -> bool:
        """Return whether the Ollama server responds to its model-list endpoint."""
        self._request("/api/tags")
        return True

    def list_models(self) -> list[ModelInfo]:
        result = self._request("/api/tags")
        models = result.get("models", [])
        if not isinstance(models, list):
            raise ProviderError("Ollama returned an invalid model list.")

        discovered: list[ModelInfo] = []
        for item in models:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                discovered.append(
                    ModelInfo(identifier=item["name"], display_name=item["name"])
                )
        return discovered

    def pull_model(
        self,
        model: str,
        progress_callback: Callable[[dict[str, Any]], None] | None = None,
        cancel_event: Event | None = None,
    ) -> None:
        """Download a model from Ollama, forwarding progress updates.

        Cancellation is checked between streamed response lines. A read already
               in progress is bounded by the provider timeout.
        """
        if not model.strip():
            raise ValueError("A model name must be provided.")

        payload = json.dumps({"name": model.strip(), "stream": True}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/pull",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        completed = False
        try:
            with urlopen(request, timeout=self.timeout) as response:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise ProviderError("Model installation was cancelled.")
                    line = response.readline()
                    if not line:
                        break
                    try:
                        update = json.loads(line.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise ProviderError(
                            "Ollama returned an invalid model-download update."
                        ) from exc
                    if not isinstance(update, dict):
                        raise ProviderError(
                            "Ollama returned an unexpected model-download update."
                        )
                    if update.get("error"):
                        raise ProviderError(
                            f"Ollama could not install the model: {str(update['error'])[:300]}"
                        )
                    if progress_callback is not None:
                        progress_callback(update)
                    if update.get("status") == "success":
                        completed = True
                        break
        except HTTPError as exc:
            raise ProviderError(
                f"Ollama returned HTTP {exc.code} while installing the model."
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ProviderError(
                "Could not complete the model download. Check that Ollama is running."
            ) from exc

        if not completed:
            if cancel_event is not None and cancel_event.is_set():
                raise ProviderError("Model installation was cancelled.")
            raise ProviderError("Ollama ended the model download before confirming success.")

    def chat(
        self, model: str, messages: Sequence[ChatMessage]
    ) -> ChatResponse:
        if not model.strip():
            raise ValueError("A model name must be selected.")
        if not messages:
            raise ValueError("At least one chat message is required.")

        result = self._request(
            "/api/chat",
            {
                "model": model,
                "messages": [
                    {"role": message.role, "content": message.content}
                    for message in messages
                ],
                "stream": False,
            },
        )
        message = result.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ProviderError("Ollama response did not contain message text.")

        return ChatResponse(
            content=content,
            model=str(result.get("model", model)),
            provider=self.provider_id,
            prompt_tokens=result.get("prompt_eval_count"),
            completion_tokens=result.get("eval_count"),
        )

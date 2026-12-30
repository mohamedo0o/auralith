"""Validated JSON persistence for Auralith configuration."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from auralith.config.migrations import ConfigMigrationError, migrate_config_payload
from auralith.config.models import AuralithConfig


class ConfigLoadError(Exception):
    """Raised when an existing configuration cannot be read or validated."""


class ConfigSaveError(Exception):
    """Raised when a configuration cannot be safely serialized or saved."""


def _unique_object_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate keys instead of silently accepting the last value."""

    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_nonstandard_constant(value: str) -> None:
    """Reject NaN and Infinity, which are not valid JSON values."""

    raise ValueError(f"Invalid JSON numeric constant: {value}")


class ConfigStore:
    """Load and atomically save one versioned configuration document.

    The path is injected by the caller so platform-specific location policy can
    be decided by the application layer. A missing file represents a fresh
    installation and returns an empty configuration without creating a file.
    """

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)

    def load(self) -> AuralithConfig:
        """Load, migrate, and validate a file without modifying the source file."""

        try:
            raw_text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return AuralithConfig()
        except (OSError, UnicodeError) as exc:
            raise ConfigLoadError(
                f"Could not read configuration file '{self.path}': {exc}"
            ) from exc

        try:
            payload = json.loads(
                raw_text,
                object_pairs_hook=_unique_object_keys,
                parse_constant=_reject_nonstandard_constant,
            )
            migrated_payload = migrate_config_payload(payload)
            return AuralithConfig.model_validate(migrated_payload)
        except (
            json.JSONDecodeError,
            UnicodeError,
            ValueError,
            ValidationError,
            ConfigMigrationError,
        ) as exc:
            raise ConfigLoadError(
                f"Configuration file '{self.path}' is invalid or cannot be migrated: {exc}"
            ) from exc

    def save(self, config: AuralithConfig) -> None:
        """Validate and atomically replace the file with formatted UTF-8 JSON."""

        try:
            validated = AuralithConfig.model_validate(config.model_dump(mode="python"))
            serialized = json.dumps(
                validated.model_dump(mode="json"),
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            ) + "\n"
        except (TypeError, ValueError, ValidationError) as exc:
            raise ConfigSaveError(f"Configuration cannot be serialized: {exc}") from exc

        temporary_path: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                dir=self.path.parent,
            )
            temporary_path = Path(temporary_name)

            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(serialized)
                stream.flush()
                os.fsync(stream.fileno())

            os.replace(temporary_path, self.path)
            temporary_path = None
        except OSError as exc:
            raise ConfigSaveError(
                f"Could not safely save configuration to '{self.path}': {exc}"
            ) from exc
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

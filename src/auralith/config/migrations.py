"""Explicit, sequential migrations for persisted Auralith configuration."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from copy import deepcopy
from typing import Any


CURRENT_CONFIG_SCHEMA_VERSION = 1
ConfigMigration = Callable[[dict[str, Any]], dict[str, Any]]
CONFIG_MIGRATIONS: dict[int, ConfigMigration] = {}


class ConfigMigrationError(Exception):
    """Raised when a configuration cannot be migrated safely."""


def migrate_config_payload(
    payload: Any,
    *,
    migrations: Mapping[int, ConfigMigration] | None = None,
    target_version: int = CURRENT_CONFIG_SCHEMA_VERSION,
) -> dict[str, Any]:
    """Migrate a decoded configuration payload to the requested schema version.

    A migration keyed by N must transform schema N into schema N+1 and must
    explicitly set the resulting schema_version. The input is never mutated.
    """
    if not isinstance(payload, dict):
        raise ConfigMigrationError("Configuration root must be a JSON object.")

    version = payload.get("schema_version")
    if isinstance(version, bool) or not isinstance(version, int):
        raise ConfigMigrationError("Configuration schema_version must be an integer.")
    if version < 1:
        raise ConfigMigrationError(f"Unsupported configuration schema_version: {version}.")
    if (
        isinstance(target_version, bool)
        or not isinstance(target_version, int)
        or target_version < 1
    ):
        raise ValueError("Target schema version must be a positive integer.")
    if version > target_version:
        raise ConfigMigrationError(
            f"Configuration schema version {version} is newer than supported "
            f"version {target_version}."
        )

    registry = CONFIG_MIGRATIONS if migrations is None else migrations
    migrated = deepcopy(payload)

    while version < target_version:
        migration = registry.get(version)
        if migration is None:
            raise ConfigMigrationError(
                f"No migration is registered for configuration schema "
                f"version {version}."
            )
        try:
            next_payload = migration(deepcopy(migrated))
        except Exception as exc:
            raise ConfigMigrationError(
                f"Migration from schema version {version} failed: {exc}"
            ) from exc
        if not isinstance(next_payload, dict):
            raise ConfigMigrationError(
                f"Migration from schema version {version} did not return an object."
            )
        next_version = next_payload.get("schema_version")
        if (
            isinstance(next_version, bool)
            or not isinstance(next_version, int)
            or next_version != version + 1
        ):
            raise ConfigMigrationError(
                f"Migration from schema version {version} must produce schema "
                f"version {version + 1}."
            )
        migrated = next_payload
        version = next_version

    return migrated

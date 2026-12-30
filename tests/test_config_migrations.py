from __future__ import annotations

from typing import Any

import pytest

from auralith.config.migrations import (
    CURRENT_CONFIG_SCHEMA_VERSION,
    ConfigMigrationError,
    migrate_config_payload,
)


def test_current_schema_payload_is_unchanged() -> None:
    payload = {"schema_version": CURRENT_CONFIG_SCHEMA_VERSION, "profiles": []}

    migrated = migrate_config_payload(payload)

    assert migrated == payload
    assert migrated is not payload
    assert payload == {"schema_version": CURRENT_CONFIG_SCHEMA_VERSION, "profiles": []}


@pytest.mark.parametrize("version", [0, -1, 2, True, "1", None])
def test_rejects_invalid_or_unsupported_schema_versions(version: Any) -> None:
    with pytest.raises(ConfigMigrationError):
        migrate_config_payload({"schema_version": version})


def test_rejects_non_object_root() -> None:
    with pytest.raises(ConfigMigrationError, match="JSON object"):
        migrate_config_payload([])


def test_requires_explicit_migration_for_older_version() -> None:
    with pytest.raises(ConfigMigrationError, match="No migration is registered"):
        migrate_config_payload({"schema_version": 1}, target_version=2)


def test_applies_registered_migrations_sequentially() -> None:
    def migrate_one_to_two(data: dict[str, Any]) -> dict[str, Any]:
        data["new_setting"] = "default"
        data["schema_version"] = 2
        return data

    def migrate_two_to_three(data: dict[str, Any]) -> dict[str, Any]:
        data["another_setting"] = True
        data["schema_version"] = 3
        return data

    original = {"schema_version": 1, "existing": "preserved"}
    result = migrate_config_payload(
        original,
        migrations={1: migrate_one_to_two, 2: migrate_two_to_three},
        target_version=3,
    )

    assert result == {
        "schema_version": 3,
        "existing": "preserved",
        "new_setting": "default",
        "another_setting": True,
    }
    assert original == {"schema_version": 1, "existing": "preserved"}


def test_rejects_migration_that_skips_a_version() -> None:
    def skip_version(data: dict[str, Any]) -> dict[str, Any]:
        data["schema_version"] = 3
        return data

    with pytest.raises(ConfigMigrationError, match="must produce schema version 2"):
        migrate_config_payload(
            {"schema_version": 1},
            migrations={1: skip_version},
            target_version=2,
        )


def test_wraps_migration_failure() -> None:
    def broken_migration(data: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("simulated migration failure")

    with pytest.raises(ConfigMigrationError, match="simulated migration failure"):
        migrate_config_payload(
            {"schema_version": 1},
            migrations={1: broken_migration},
            target_version=2,
        )

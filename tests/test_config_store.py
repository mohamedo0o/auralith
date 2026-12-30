from uuid import UUID

import pytest
from pydantic import ValidationError

from auralith.config import (
    AuralithConfig,
    Capability,
    CapabilityStatus,
    CapabilityVerification,
    ConfigLoadError,
    ConfigSaveError,
    ConfigStore,
    Profile,
    ProfileTemplateId,
    ProviderConnection,
    Workspace,
)

CONNECTION_ID = UUID("00000000-0000-0000-0000-000000000001")
PROFILE_ID = UUID("00000000-0000-0000-0000-000000000002")
WORKSPACE_ID = UUID("00000000-0000-0000-0000-000000000003")


def sample_config() -> AuralithConfig:
    return AuralithConfig(
        provider_connections=[
            ProviderConnection(
                id=CONNECTION_ID,
                adapter_id="ollama",
                name="Local Ollama",
                endpoint="http://127.0.0.1:11434",
                credential_ref="windows-credential:ollama-test",
            )
        ],
        profiles=[
            Profile(
                id=PROFILE_ID,
                name="My assistant",
                template_id=ProfileTemplateId.EVERYDAY_ASSISTANT,
                provider_connection_id=CONNECTION_ID,
                model_id="example:latest",
                capability_verification=CapabilityVerification(
                    provider_connection_id=CONNECTION_ID,
                    model_id="example:latest",
                    verified_at="2026-12-30T18:00:00Z",
                    capabilities={
                        Capability.TEXT: CapabilityStatus.SUPPORTED,
                        Capability.VISION: CapabilityStatus.UNKNOWN,
                    },
                ),
            )
        ],
        workspaces=[
            Workspace(
                id=WORKSPACE_ID,
                name="Personal",
                default_profile_id=PROFILE_ID,
                task_assignments={"coding": PROFILE_ID},
            )
        ],
        global_default_profile_id=PROFILE_ID,
    )


def test_save_and_load_round_trip(tmp_path) -> None:
    store = ConfigStore(tmp_path / "settings" / "config.json")
    expected = sample_config()

    store.save(expected)
    actual = store.load()

    assert actual == expected
    assert store.path.exists()
    assert store.path.read_text(encoding="utf-8").endswith("\n")


def test_missing_file_returns_empty_config_without_creating_file(tmp_path) -> None:
    path = tmp_path / "not-created.json"

    config = ConfigStore(path).load()

    assert config == AuralithConfig()
    assert not path.exists()


def test_malformed_json_raises_recoverable_load_error_and_preserves_file(tmp_path) -> None:
    path = tmp_path / "config.json"
    contents = '{"schema_version": 1,'
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="is invalid"):
        ConfigStore(path).load()

    assert path.read_text(encoding="utf-8") == contents


def test_schema_invalid_json_raises_load_error(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"schema_version": 99}', encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="schema_version"):
        ConfigStore(path).load()


def test_duplicate_json_keys_are_rejected(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"schema_version": 1, "schema_version": 1}', encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="Duplicate JSON object key"):
        ConfigStore(path).load()


def test_nonstandard_json_numbers_are_rejected(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"schema_version": 1, "unexpected": NaN}', encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="Invalid JSON numeric constant"):
        ConfigStore(path).load()


def test_failed_atomic_replace_preserves_previous_file(tmp_path, monkeypatch) -> None:
    path = tmp_path / "config.json"
    original = '{"schema_version": 1}\n'
    path.write_text(original, encoding="utf-8")
    store = ConfigStore(path)

    def fail_replace(source, destination) -> None:
        raise OSError("simulated replace failure")

    monkeypatch.setattr("auralith.config.store.os.replace", fail_replace)

    with pytest.raises(ConfigSaveError, match="simulated replace failure"):
        store.save(sample_config())

    assert path.read_text(encoding="utf-8") == original
    assert list(tmp_path.glob(".config.json.*.tmp")) == []


def test_saved_file_contains_credential_reference_not_secret(tmp_path) -> None:
    path = tmp_path / "config.json"
    ConfigStore(path).save(sample_config())

    contents = path.read_text(encoding="utf-8")

    assert "windows-credential:ollama-test" in contents
    assert '"api_key"' not in contents
    assert "secret-value" not in contents


def test_invalid_mutated_model_is_not_written(tmp_path) -> None:
    path = tmp_path / "config.json"
    store = ConfigStore(path)
    config = sample_config()
    config.profiles[0].generation["temperature"] = float("nan")

    with pytest.raises(ConfigSaveError, match="cannot be serialized"):
        store.save(config)

    assert not path.exists()


def test_config_load_error_is_not_a_pydantic_validation_error(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"schema_version": 1, "unexpected": true}', encoding="utf-8")

    with pytest.raises(ConfigLoadError) as error:
        ConfigStore(path).load()

    assert isinstance(error.value.__cause__, ValidationError)


def test_invalid_utf8_file_raises_recoverable_load_error(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(b"\\xff\\xfe")

    with pytest.raises(ConfigLoadError, match="Could not read configuration file"):
        ConfigStore(path).load()



def test_unsupported_schema_version_preserves_original_file(tmp_path) -> None:
    path = tmp_path / "config.json"
    contents = '{"schema_version": 2, "user_data": "keep"}'
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="schema_version"):
        ConfigStore(path).load()

    assert path.read_text(encoding="utf-8") == contents

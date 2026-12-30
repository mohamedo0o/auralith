from uuid import UUID

import pytest
from pydantic import ValidationError

from auralith.config import (
    BUILTIN_PROFILE_TEMPLATES,
    AuralithConfig,
    Capability,
    CapabilityStatus,
    CapabilityVerification,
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
            )
        ],
        profiles=[
            Profile(
                id=PROFILE_ID,
                name="My assistant",
                template_id=ProfileTemplateId.EVERYDAY_ASSISTANT,
                provider_connection_id=CONNECTION_ID,
                model_id="example:latest",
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


def test_valid_configuration_and_shared_profile_references() -> None:
    config = sample_config()
    second_workspace = Workspace(
        id=UUID("00000000-0000-0000-0000-000000000004"),
        name="CyberLab",
        default_profile_id=PROFILE_ID,
    )
    config.workspaces.append(second_workspace)

    assert config.profiles[0].id == config.workspaces[1].default_profile_id


def test_configuration_defaults_to_empty_collections() -> None:
    config = AuralithConfig()

    assert config.schema_version == 1
    assert config.provider_connections == []
    assert config.profiles == []
    assert config.workspaces == []
    assert config.global_default_profile_id is None


def test_rejects_unsupported_schema_version() -> None:
    with pytest.raises(ValidationError):
        AuralithConfig(schema_version=2)


def test_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        ProviderConnection(
            id=CONNECTION_ID,
            adapter_id="ollama",
            name="Local",
            api_key="must-not-be-here",
        )


def test_rejects_duplicate_ids() -> None:
    config = sample_config().model_dump()
    config["provider_connections"].append(config["provider_connections"][0])

    with pytest.raises(ValidationError, match="Duplicate provider connection ID"):
        AuralithConfig.model_validate(config)


def test_rejects_profile_with_missing_provider_connection() -> None:
    config = sample_config().model_dump()
    config["profiles"][0]["provider_connection_id"] = (
        "00000000-0000-0000-0000-000000000099"
    )

    with pytest.raises(ValidationError, match="missing provider connection"):
        AuralithConfig.model_validate(config)


def test_rejects_workspace_with_missing_profile_reference() -> None:
    config = sample_config().model_dump()
    config["workspaces"][0]["default_profile_id"] = (
        "00000000-0000-0000-0000-000000000099"
    )

    with pytest.raises(ValidationError, match="references a missing profile"):
        AuralithConfig.model_validate(config)


def test_rejects_missing_global_default_profile() -> None:
    config = sample_config().model_dump()
    config["global_default_profile_id"] = "00000000-0000-0000-0000-000000000099"

    with pytest.raises(ValidationError, match="Global default"):
        AuralithConfig.model_validate(config)


def test_capability_verification_has_three_distinct_states() -> None:
    verification = CapabilityVerification(
        provider_connection_id=CONNECTION_ID,
        model_id="example:latest",
        verified_at="2026-12-30T18:00:00Z",
        capabilities={
            Capability.TEXT: CapabilityStatus.SUPPORTED,
            Capability.VISION: CapabilityStatus.UNSUPPORTED,
            Capability.STREAMING: CapabilityStatus.UNKNOWN,
        },
    )

    assert verification.capabilities[Capability.TEXT] is CapabilityStatus.SUPPORTED
    assert verification.capabilities[Capability.VISION] is CapabilityStatus.UNSUPPORTED
    assert verification.capabilities[Capability.STREAMING] is CapabilityStatus.UNKNOWN


def test_rejects_capability_verification_for_different_model() -> None:
    with pytest.raises(ValidationError, match="must match the profile"):
        Profile(
            id=PROFILE_ID,
            name="Mismatch",
            template_id=ProfileTemplateId.CODING,
            provider_connection_id=CONNECTION_ID,
            model_id="selected:model",
            capability_verification=CapabilityVerification(
                provider_connection_id=CONNECTION_ID,
                model_id="different:model",
                verified_at="2026-12-30T18:00:00Z",
            ),
        )


def test_six_templates_are_definitions_not_created_profiles() -> None:
    assert len(BUILTIN_PROFILE_TEMPLATES) == 6
    assert {template.id for template in BUILTIN_PROFILE_TEMPLATES} == {
        ProfileTemplateId.EVERYDAY_ASSISTANT,
        ProfileTemplateId.CYBERLAB,
        ProfileTemplateId.CODING,
        ProfileTemplateId.RESEARCH,
        ProfileTemplateId.VISION,
        ProfileTemplateId.BACKGROUND_TASKS,
    }
    assert AuralithConfig().profiles == []

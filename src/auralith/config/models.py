"""Versioned Pydantic models for Auralith configuration."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ConfigModel(BaseModel):
    """Base class that rejects unrecognized configuration fields."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class Capability(StrEnum):
    TEXT = "text"
    VISION = "vision"
    TOOL_CALLING = "tool_calling"
    STRUCTURED_OUTPUT = "structured_output"
    STREAMING = "streaming"


class CapabilityStatus(StrEnum):
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


class ProfileTemplateId(StrEnum):
    EVERYDAY_ASSISTANT = "everyday_assistant"
    CYBERLAB = "cyberlab"
    CODING = "coding"
    RESEARCH = "research"
    VISION = "vision"
    BACKGROUND_TASKS = "background_tasks"
    CUSTOM = "custom"


class CapabilityVerification(ConfigModel):
    """A timestamped capability snapshot for one exact connection/model pair."""

    provider_connection_id: UUID
    model_id: str = Field(min_length=1)
    verified_at: datetime
    capabilities: dict[Capability, CapabilityStatus] = Field(default_factory=dict)


class ProviderConnection(ConfigModel):
    """A configured instance of a provider adapter; secrets live elsewhere."""

    id: UUID
    adapter_id: str = Field(pattern=r"^[a-z][a-z0-9_-]*$")
    name: str = Field(min_length=1)
    endpoint: str | None = None
    credential_ref: str | None = None
    enabled: bool = True


GenerationValue = str | int | float | bool | None


class Profile(ConfigModel):
    """Reusable provider/model configuration, independent of any workspace."""

    id: UUID
    name: str = Field(min_length=1)
    template_id: ProfileTemplateId
    provider_connection_id: UUID
    model_id: str = Field(min_length=1)
    enabled: bool = True
    generation: dict[str, GenerationValue] = Field(default_factory=dict)
    required_capabilities: list[Capability] = Field(
        default_factory=lambda: [Capability.TEXT]
    )
    capability_verification: CapabilityVerification | None = None

    @model_validator(mode="after")
    def verification_matches_selected_model(self) -> Profile:
        verification = self.capability_verification
        if verification is not None and (
            verification.provider_connection_id != self.provider_connection_id
            or verification.model_id != self.model_id
        ):
            raise ValueError(
                "Capability verification must match the profile's selected "
                "provider connection and model."
            )
        return self


class Workspace(ConfigModel):
    """Workspace defaults and task assignments reference shared profiles."""

    id: UUID
    name: str = Field(min_length=1)
    default_profile_id: UUID | None = None
    task_assignments: dict[str, UUID] = Field(default_factory=dict)


class AuralithConfig(ConfigModel):
    """Root configuration document. Persistence is implemented in a later stage."""

    schema_version: Literal[1] = 1
    global_default_profile_id: UUID | None = None
    provider_connections: list[ProviderConnection] = Field(default_factory=list)
    profiles: list[Profile] = Field(default_factory=list)
    workspaces: list[Workspace] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_ids_and_references(self) -> AuralithConfig:
        connection_ids = [item.id for item in self.provider_connections]
        profile_ids = [item.id for item in self.profiles]
        workspace_ids = [item.id for item in self.workspaces]

        self._require_unique("provider connection", connection_ids)
        self._require_unique("profile", profile_ids)
        self._require_unique("workspace", workspace_ids)

        connection_id_set = set(connection_ids)
        profile_id_set = set(profile_ids)

        for profile in self.profiles:
            if profile.provider_connection_id not in connection_id_set:
                raise ValueError(
                    f"Profile '{profile.name}' references a missing provider connection."
                )

        if (
            self.global_default_profile_id is not None
            and self.global_default_profile_id not in profile_id_set
        ):
            raise ValueError("Global default references a missing profile.")

        for workspace in self.workspaces:
            references = list(workspace.task_assignments.values())
            if workspace.default_profile_id is not None:
                references.append(workspace.default_profile_id)
            if any(profile_id not in profile_id_set for profile_id in references):
                raise ValueError(
                    f"Workspace '{workspace.name}' references a missing profile."
                )

        return self

    @staticmethod
    def _require_unique(kind: str, values: list[UUID]) -> None:
        if len(values) != len(set(values)):
            raise ValueError(f"Duplicate {kind} ID.")


class ProfileTemplateDefinition(ConfigModel):
    """Descriptive template metadata; this is not a configured profile."""

    id: ProfileTemplateId
    name: str
    description: str
    required_capabilities: tuple[Capability, ...]


BUILTIN_PROFILE_TEMPLATES: tuple[ProfileTemplateDefinition, ...] = (
    ProfileTemplateDefinition(
        id=ProfileTemplateId.EVERYDAY_ASSISTANT,
        name="Everyday Assistant",
        description="General conversation, questions, planning, and everyday help.",
        required_capabilities=(Capability.TEXT,),
    ),
    ProfileTemplateDefinition(
        id=ProfileTemplateId.CYBERLAB,
        name="CyberLab",
        description=(
            "CTF and lab learning, authorized security analysis, code review, "
            "and security reports. Does not grant tool permissions."
        ),
        required_capabilities=(Capability.TEXT,),
    ),
    ProfileTemplateDefinition(
        id=ProfileTemplateId.CODING,
        name="Coding",
        description="Code explanation, generation, debugging, and software engineering.",
        required_capabilities=(Capability.TEXT,),
    ),
    ProfileTemplateDefinition(
        id=ProfileTemplateId.RESEARCH,
        name="Research",
        description="Research synthesis and scientific or technical analysis.",
        required_capabilities=(Capability.TEXT,),
    ),
    ProfileTemplateDefinition(
        id=ProfileTemplateId.VISION,
        name="Vision",
        description=(
            "Analysis of user-provided images; screen access is a separate permission."
        ),
        required_capabilities=(Capability.TEXT, Capability.VISION),
    ),
    ProfileTemplateDefinition(
        id=ProfileTemplateId.BACKGROUND_TASKS,
        name="Background Tasks",
        description="User-approved longer-running tasks with bounded execution.",
        required_capabilities=(Capability.TEXT,),
    ),
)

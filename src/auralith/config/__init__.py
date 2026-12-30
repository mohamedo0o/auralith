"""Configuration schemas, persistence, and built-in profile templates."""

from auralith.config.models import (
    BUILTIN_PROFILE_TEMPLATES,
    AuralithConfig,
    Capability,
    CapabilityStatus,
    CapabilityVerification,
    Profile,
    ProfileTemplateDefinition,
    ProfileTemplateId,
    ProviderConnection,
    Workspace,
)
from auralith.config.store import ConfigLoadError, ConfigSaveError, ConfigStore

__all__ = [
    "AuralithConfig",
    "BUILTIN_PROFILE_TEMPLATES",
    "Capability",
    "CapabilityStatus",
    "CapabilityVerification",
    "ConfigLoadError",
    "ConfigSaveError",
    "ConfigStore",
    "Profile",
    "ProfileTemplateDefinition",
    "ProfileTemplateId",
    "ProviderConnection",
    "Workspace",
]

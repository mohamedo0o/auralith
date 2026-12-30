"""Configuration schemas, migrations, persistence, and built-in templates."""

from auralith.config.migrations import (
    CURRENT_CONFIG_SCHEMA_VERSION,
    ConfigMigrationError,
    migrate_config_payload,
)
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
    "BUILTIN_PROFILE_TEMPLATES",
    "AuralithConfig",
    "Capability",
    "CapabilityStatus",
    "CapabilityVerification",
    "CURRENT_CONFIG_SCHEMA_VERSION",
    "ConfigLoadError",
    "ConfigMigrationError",
    "ConfigSaveError",
    "ConfigStore",
    "Profile",
    "ProfileTemplateDefinition",
    "ProfileTemplateId",
    "ProviderConnection",
    "Workspace",
    "migrate_config_payload",
]

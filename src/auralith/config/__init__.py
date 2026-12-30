"""Configuration schemas, migrations, persistence, and built-in templates."""

from auralith.config.migrations import (
    CONFIG_MIGRATIONS,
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
from auralith.config.router import (
    ProfileRouter,
    ProfileSelectionOutcome,
    ProviderModelChecker,
    ProviderModelStatus,
    RoutingErrorCode,
    RoutingOutcome,
    RoutingSource,
    TaskRequest,
    TaskType,
)
from auralith.config.store import ConfigLoadError, ConfigSaveError, ConfigStore

__all__ = [
    "BUILTIN_PROFILE_TEMPLATES",
    "CONFIG_MIGRATIONS",
    "CURRENT_CONFIG_SCHEMA_VERSION",
    "AuralithConfig",
    "Capability",
    "CapabilityStatus",
    "CapabilityVerification",
    "ConfigLoadError",
    "ConfigMigrationError",
    "ConfigSaveError",
    "ConfigStore",
    "Profile",
    "ProfileRouter",
    "ProfileSelectionOutcome",
    "ProfileTemplateDefinition",
    "ProfileTemplateId",
    "ProviderConnection",
    "ProviderModelChecker",
    "ProviderModelStatus",
    "RoutingErrorCode",
    "RoutingOutcome",
    "RoutingSource",
    "TaskRequest",
    "TaskType",
    "Workspace",
    "migrate_config_payload",
]

"""Deterministic profile selection and pre-dispatch validation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from auralith.config.models import (
    AuralithConfig,
    Capability,
    CapabilityStatus,
    Profile,
    ProviderConnection,
)


class TaskType(StrEnum):
    """Stable task identifiers; display labels belong to the UI."""

    GENERAL_CHAT = "general_chat"
    CODING = "coding"
    RESEARCH = "research"
    VISION = "vision"
    BACKGROUND_TASK = "background_task"


class RoutingSource(StrEnum):
    EXPLICIT_TASK_PROFILE = "explicit_task_profile"
    WORKSPACE_TASK_ASSIGNMENT = "workspace_task_assignment"
    WORKSPACE_DEFAULT = "workspace_default"
    GLOBAL_DEFAULT = "global_default"


class RoutingErrorCode(StrEnum):
    INVALID_TASK_TYPE = "invalid_task_type"
    WORKSPACE_NOT_FOUND = "workspace_not_found"
    PROFILE_SELECTION_REQUIRED = "profile_selection_required"
    PROFILE_NOT_FOUND = "profile_not_found"
    PROFILE_DISABLED = "profile_disabled"
    CONNECTION_NOT_FOUND = "connection_not_found"
    CONNECTION_DISABLED = "connection_disabled"
    PROVIDER_UNREACHABLE = "provider_unreachable"
    MODEL_UNAVAILABLE = "model_unavailable"
    PROVIDER_CHECK_FAILED = "provider_check_failed"
    CAPABILITY_VERIFICATION_MISSING = "capability_verification_missing"
    CAPABILITY_VERIFICATION_MISMATCH = "capability_verification_mismatch"
    CAPABILITY_VERIFICATION_STALE = "capability_verification_stale"
    CAPABILITY_UNSUPPORTED = "capability_unsupported"
    CAPABILITY_UNKNOWN = "capability_unknown"


@dataclass(frozen=True)
class TaskRequest:
    """Routing inputs for one task; an explicit profile applies to this task only."""

    task_type: str
    workspace_id: UUID | None = None
    explicit_profile_id: UUID | None = None
    required_capabilities: frozenset[Capability] = frozenset({Capability.TEXT})


@dataclass(frozen=True)
class ProviderModelStatus:
    """Preflight result; detail must be sanitized and safe to display to users."""

    connection_reachable: bool
    model_available: bool
    detail: str | None = None


class ProviderModelChecker(Protocol):
    """Injected preflight boundary; implementations may query a provider."""

    def check_model(
        self, connection: ProviderConnection, model_id: str
    ) -> ProviderModelStatus:
        """Check reachability and exact model availability without sending task content."""


@dataclass(frozen=True)
class ProfileSelectionOutcome:
    """Pure profile-selection result, before provider/model validation."""

    profile: Profile | None = None
    source: RoutingSource | None = None
    error_code: RoutingErrorCode | None = None
    message: str | None = None

    @property
    def is_success(self) -> bool:
        return self.profile is not None and self.source is not None


@dataclass(frozen=True)
class RoutingOutcome:
    """Either a validated routing decision or a structured, user-actionable failure."""

    profile: Profile | None = None
    connection: ProviderConnection | None = None
    source: RoutingSource | None = None
    error_code: RoutingErrorCode | None = None
    message: str | None = None

    @property
    def is_success(self) -> bool:
        return self.profile is not None and self.connection is not None


class ProfileRouter:
    """Resolve profiles deterministically and validate them before task dispatch.

    Selection is a pure operation over the configuration and task request.
    Preflight validation uses an injected checker. The router never dispatches
    task content, retries, or substitutes another profile/provider/model.
    """

    def __init__(
        self,
        provider_checker: ProviderModelChecker,
        *,
        verification_max_age: timedelta | None = None,
    ) -> None:
        if verification_max_age is not None and verification_max_age <= timedelta(0):
            raise ValueError("verification_max_age must be positive.")
        self._provider_checker = provider_checker
        self._verification_max_age = verification_max_age

    def select_profile(
        self, config: AuralithConfig, request: TaskRequest
    ) -> ProfileSelectionOutcome:
        """Select the first configured candidate without performing provider checks."""

        try:
            task_type = TaskType(request.task_type)
        except ValueError:
            return self._selection_failure(
                RoutingErrorCode.INVALID_TASK_TYPE,
                f"Unknown task identifier: {request.task_type!r}.",
            )

        workspace = None
        if request.workspace_id is not None:
            workspace = next(
                (item for item in config.workspaces if item.id == request.workspace_id),
                None,
            )
            if workspace is None:
                return self._selection_failure(
                    RoutingErrorCode.WORKSPACE_NOT_FOUND,
                    "The active workspace does not exist in the current configuration.",
                )

        candidate_id: UUID | None = None
        source: RoutingSource | None = None
        if request.explicit_profile_id is not None:
            candidate_id = request.explicit_profile_id
            source = RoutingSource.EXPLICIT_TASK_PROFILE
        elif workspace is not None and task_type.value in workspace.task_assignments:
            candidate_id = workspace.task_assignments[task_type.value]
            source = RoutingSource.WORKSPACE_TASK_ASSIGNMENT
        elif workspace is not None and workspace.default_profile_id is not None:
            candidate_id = workspace.default_profile_id
            source = RoutingSource.WORKSPACE_DEFAULT
        elif config.global_default_profile_id is not None:
            candidate_id = config.global_default_profile_id
            source = RoutingSource.GLOBAL_DEFAULT

        if candidate_id is None or source is None:
            return self._selection_failure(
                RoutingErrorCode.PROFILE_SELECTION_REQUIRED,
                "No profile applies to this task. Choose a profile or configure a workspace/global default.",
            )

        profile = next((item for item in config.profiles if item.id == candidate_id), None)
        if profile is None:
            return self._selection_failure(
                RoutingErrorCode.PROFILE_NOT_FOUND,
                "The selected profile does not exist.",
            )

        return ProfileSelectionOutcome(profile=profile, source=source)

    def validate_selection(
        self,
        config: AuralithConfig,
        request: TaskRequest,
        selection: ProfileSelectionOutcome,
        *,
        now: datetime | None = None,
    ) -> RoutingOutcome:
        """Validate one already-selected profile without trying a lower-priority option."""

        if not selection.is_success:
            return self._failure(
                selection.error_code or RoutingErrorCode.PROFILE_SELECTION_REQUIRED,
                selection.message or "No profile was selected.",
            )

        selected_profile = selection.profile
        source = selection.source
        assert selected_profile is not None
        assert source is not None

        profile = next(
            (item for item in config.profiles if item.id == selected_profile.id),
            None,
        )
        if profile is None:
            return self._failure(
                RoutingErrorCode.PROFILE_NOT_FOUND,
                "The selected profile no longer exists in the current configuration.",
            )
        try:
            task_type = TaskType(request.task_type)
        except ValueError:
            return self._failure(
                RoutingErrorCode.INVALID_TASK_TYPE,
                f"Unknown task identifier: {request.task_type!r}.",
            )

        if not profile.enabled:
            return self._failure(
                RoutingErrorCode.PROFILE_DISABLED,
                f"Selected profile {profile.name!r} is disabled.",
            )

        connection = next(
            (
                item
                for item in config.provider_connections
                if item.id == profile.provider_connection_id
            ),
            None,
        )
        if connection is None:
            return self._failure(
                RoutingErrorCode.CONNECTION_NOT_FOUND,
                "The selected profile references a missing provider connection.",
            )
        if not connection.enabled:
            return self._failure(
                RoutingErrorCode.CONNECTION_DISABLED,
                f"Provider connection {connection.name!r} is disabled.",
            )

        required = set(profile.required_capabilities) | set(request.required_capabilities)
        if task_type is TaskType.VISION:
            required.add(Capability.VISION)

        verification = profile.capability_verification
        if verification is None:
            return self._failure(
                RoutingErrorCode.CAPABILITY_VERIFICATION_MISSING,
                "Required capabilities have not been verified for the selected model.",
            )
        if (
            verification.provider_connection_id != connection.id
            or verification.model_id != profile.model_id
        ):
            return self._failure(
                RoutingErrorCode.CAPABILITY_VERIFICATION_MISMATCH,
                "Capability verification does not match the selected provider connection and model.",
            )

        current_time = now or datetime.now(UTC)
        if current_time.tzinfo is None or current_time.utcoffset() is None:
            return self._failure(
                RoutingErrorCode.CAPABILITY_VERIFICATION_STALE,
                "The routing clock must provide a timezone-aware timestamp.",
            )
        verified_at = verification.verified_at
        if verified_at.tzinfo is None or verified_at.utcoffset() is None:
            return self._failure(
                RoutingErrorCode.CAPABILITY_VERIFICATION_STALE,
                "Capability verification has no timezone-aware timestamp.",
            )
        if verified_at > current_time:
            return self._failure(
                RoutingErrorCode.CAPABILITY_VERIFICATION_STALE,
                "Capability verification timestamp is in the future.",
            )
        if (
            self._verification_max_age is not None
            and current_time - verified_at > self._verification_max_age
        ):
            return self._failure(
                RoutingErrorCode.CAPABILITY_VERIFICATION_STALE,
                "Capability verification is older than the configured freshness limit.",
            )

        for capability in sorted(required, key=lambda item: item.value):
            capability_status = verification.capabilities.get(
                capability, CapabilityStatus.UNKNOWN
            )
            if capability_status == CapabilityStatus.UNSUPPORTED:
                return self._failure(
                    RoutingErrorCode.CAPABILITY_UNSUPPORTED,
                    f"The selected model does not support required capability {capability.value!r}.",
                )
            if capability_status != CapabilityStatus.SUPPORTED:
                return self._failure(
                    RoutingErrorCode.CAPABILITY_UNKNOWN,
                    f"Support for required capability {capability.value!r} is unknown.",
                )

        try:
            status = self._provider_checker.check_model(connection, profile.model_id)
        except Exception:  # noqa: BLE001 - isolate unexpected provider adapter failures.
            return self._failure(
                RoutingErrorCode.PROVIDER_CHECK_FAILED,
                "The provider/model preflight check failed.",
            )
        if not status.connection_reachable:
            return self._failure(
                RoutingErrorCode.PROVIDER_UNREACHABLE,
                status.detail or "The selected provider connection is unreachable.",
            )
        if not status.model_available:
            return self._failure(
                RoutingErrorCode.MODEL_UNAVAILABLE,
                status.detail or f"Model {profile.model_id!r} is unavailable on the selected connection.",
            )

        return RoutingOutcome(profile=profile, connection=connection, source=source)

    def route(
        self,
        config: AuralithConfig,
        request: TaskRequest,
        *,
        now: datetime | None = None,
    ) -> RoutingOutcome:
        """Select and validate a profile; never fall through after selection."""

        selection = self.select_profile(config, request)
        return self.validate_selection(config, request, selection, now=now)

    @staticmethod
    def _selection_failure(
        code: RoutingErrorCode, message: str
    ) -> ProfileSelectionOutcome:
        return ProfileSelectionOutcome(error_code=code, message=message)

    @staticmethod
    def _failure(code: RoutingErrorCode, message: str) -> RoutingOutcome:
        return RoutingOutcome(error_code=code, message=message)

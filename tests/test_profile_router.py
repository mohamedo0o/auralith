from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from auralith.config import (
    AuralithConfig,
    Capability,
    CapabilityStatus,
    CapabilityVerification,
    Profile,
    ProfileTemplateId,
    ProviderConnection,
    Workspace,
)
from auralith.config.router import (
    ProfileRouter,
    ProviderModelStatus,
    RoutingErrorCode,
    RoutingSource,
    TaskRequest,
    TaskType,
)

CONNECTION_ID = UUID("10000000-0000-0000-0000-000000000001")
PROFILE_A = UUID("10000000-0000-0000-0000-00000000000a")
PROFILE_B = UUID("10000000-0000-0000-0000-00000000000b")
PROFILE_C = UUID("10000000-0000-0000-0000-00000000000c")
WORKSPACE_ID = UUID("20000000-0000-0000-0000-000000000001")
OTHER_WORKSPACE_ID = UUID("20000000-0000-0000-0000-000000000002")
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


class FakeProviderChecker:
    def __init__(self, status=None):
        self.status = status or ProviderModelStatus(
            connection_reachable=True, model_available=True
        )
        self.calls = []

    def check_model(self, connection, model_id):
        self.calls.append((connection.id, model_id))
        return self.status


def make_profile(profile_id, *, enabled=True, capabilities=None, verified_at=None):
    return Profile(
        id=profile_id,
        name=f"Profile {profile_id.hex[-1]}",
        template_id=ProfileTemplateId.CUSTOM,
        provider_connection_id=CONNECTION_ID,
        model_id="local-model:latest",
        enabled=enabled,
        required_capabilities=[Capability.TEXT],
        capability_verification=CapabilityVerification(
            provider_connection_id=CONNECTION_ID,
            model_id="local-model:latest",
            verified_at=verified_at or NOW - timedelta(minutes=5),
            capabilities=capabilities
            or {Capability.TEXT: CapabilityStatus.SUPPORTED},
        ),
    )


def make_config():
    connection = ProviderConnection(
        id=CONNECTION_ID,
        adapter_id="ollama",
        name="Local test provider",
        endpoint="http://127.0.0.1:11434",
    )
    profiles = [
        make_profile(PROFILE_A),
        make_profile(PROFILE_B),
        make_profile(PROFILE_C),
    ]
    workspaces = [
        Workspace(
            id=WORKSPACE_ID,
            name="Primary",
            default_profile_id=PROFILE_B,
            task_assignments={TaskType.CODING.value: PROFILE_A},
        ),
        Workspace(
            id=OTHER_WORKSPACE_ID,
            name="Secondary",
            default_profile_id=PROFILE_C,
        ),
    ]
    return AuralithConfig(
        provider_connections=[connection],
        profiles=profiles,
        workspaces=workspaces,
        global_default_profile_id=PROFILE_C,
    )


def test_task_type_identifiers_are_stable_and_lowercase():
    assert {item.value for item in TaskType} == {
        "general_chat",
        "coding",
        "research",
        "vision",
        "background_task",
    }


def test_profile_selection_is_pure_and_does_not_check_provider():
    checker = FakeProviderChecker()
    router = ProfileRouter(checker)
    selection = router.select_profile(
        make_config(), TaskRequest("coding", workspace_id=WORKSPACE_ID)
    )
    assert selection.is_success
    assert selection.profile.id == PROFILE_A
    assert selection.source == RoutingSource.WORKSPACE_TASK_ASSIGNMENT
    assert checker.calls == []


def test_validation_rechecks_selected_profile_in_current_config():
    config = make_config()
    checker = FakeProviderChecker()
    router = ProfileRouter(checker)
    selection = router.select_profile(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID)
    )
    # Remove the assignment first so the updated config remains valid.
    config.workspaces[0].task_assignments = {}
    config.profiles = [item for item in config.profiles if item.id != PROFILE_A]
    outcome = router.validate_selection(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), selection, now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.PROFILE_NOT_FOUND
    assert checker.calls == []


def test_explicit_profile_has_highest_priority():
    config = make_config()
    outcome = ProfileRouter(FakeProviderChecker()).route(
        config,
        TaskRequest(
            task_type="coding",
            workspace_id=WORKSPACE_ID,
            explicit_profile_id=PROFILE_C,
        ),
        now=NOW,
    )
    assert outcome.is_success
    assert outcome.profile.id == PROFILE_C
    assert outcome.source == RoutingSource.EXPLICIT_TASK_PROFILE


def test_workspace_task_assignment_precedes_workspace_default():
    outcome = ProfileRouter(FakeProviderChecker()).route(
        make_config(), TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.profile.id == PROFILE_A
    assert outcome.source == RoutingSource.WORKSPACE_TASK_ASSIGNMENT


def test_workspace_default_precedes_global_default():
    outcome = ProfileRouter(FakeProviderChecker()).route(
        make_config(), TaskRequest("research", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.profile.id == PROFILE_B
    assert outcome.source == RoutingSource.WORKSPACE_DEFAULT


def test_global_default_used_when_workspace_has_no_matching_profile():
    config = make_config()
    config.workspaces[0].default_profile_id = None
    outcome = ProfileRouter(FakeProviderChecker()).route(
        config, TaskRequest("research", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.profile.id == PROFILE_C
    assert outcome.source == RoutingSource.GLOBAL_DEFAULT


def test_no_candidate_requires_profile_selection():
    config = make_config()
    config.global_default_profile_id = None
    config.workspaces[0].default_profile_id = None
    outcome = ProfileRouter(FakeProviderChecker()).route(
        config, TaskRequest("research", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.PROFILE_SELECTION_REQUIRED


def test_unknown_task_identifier_is_rejected_without_provider_check():
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        make_config(), TaskRequest("General Chat", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.INVALID_TASK_TYPE
    assert checker.calls == []


def test_unknown_workspace_is_rejected_without_global_fallback():
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        make_config(),
        TaskRequest("research", workspace_id=UUID(int=999)),
        now=NOW,
    )
    assert outcome.error_code == RoutingErrorCode.WORKSPACE_NOT_FOUND
    assert checker.calls == []


def test_disabled_high_priority_profile_does_not_fall_through():
    config = make_config()
    config.profiles[0].enabled = False
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.PROFILE_DISABLED
    assert checker.calls == []


def test_workspace_assignments_are_not_inherited_from_another_workspace():
    outcome = ProfileRouter(FakeProviderChecker()).route(
        make_config(), TaskRequest("coding", workspace_id=OTHER_WORKSPACE_ID), now=NOW
    )
    assert outcome.profile.id == PROFILE_C
    assert outcome.source == RoutingSource.WORKSPACE_DEFAULT


def test_explicit_override_does_not_mutate_config():
    config = make_config()
    original_assignment = config.workspaces[0].task_assignments[TaskType.CODING.value]
    ProfileRouter(FakeProviderChecker()).route(
        config,
        TaskRequest("coding", workspace_id=WORKSPACE_ID, explicit_profile_id=PROFILE_C),
        now=NOW,
    )
    assert config.workspaces[0].task_assignments[TaskType.CODING.value] == original_assignment


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (
            ProviderModelStatus(False, False, "offline"),
            RoutingErrorCode.PROVIDER_UNREACHABLE,
        ),
        (
            ProviderModelStatus(True, False, "missing model"),
            RoutingErrorCode.MODEL_UNAVAILABLE,
        ),
    ],
)
def test_provider_and_model_preflight_failures_block_routing(status, expected):
    checker = FakeProviderChecker(status)
    outcome = ProfileRouter(checker).route(
        make_config(), TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == expected
    assert checker.calls == [(CONNECTION_ID, "local-model:latest")]


def test_missing_capability_verification_blocks_routing():
    config = make_config()
    config.profiles[0].capability_verification = None
    outcome = ProfileRouter(FakeProviderChecker()).route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CAPABILITY_VERIFICATION_MISSING


def test_unknown_required_capability_blocks_before_provider_preflight():
    config = make_config()
    config.profiles[0].capability_verification.capabilities[Capability.TEXT] = (
        CapabilityStatus.UNKNOWN
    )
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CAPABILITY_UNKNOWN
    assert checker.calls == []


def test_unsupported_required_capability_blocks_routing():
    config = make_config()
    config.profiles[0].capability_verification.capabilities[Capability.TEXT] = (
        CapabilityStatus.UNSUPPORTED
    )
    outcome = ProfileRouter(FakeProviderChecker()).route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CAPABILITY_UNSUPPORTED


def test_mismatched_capability_verification_blocks_routing():
    config = make_config()
    config.profiles[0].capability_verification.model_id = "different-model"
    outcome = ProfileRouter(FakeProviderChecker()).route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CAPABILITY_VERIFICATION_MISMATCH


def test_stale_capability_verification_blocks_routing():
    config = make_config()
    checker = FakeProviderChecker()
    router = ProfileRouter(checker, verification_max_age=timedelta(hours=1))
    config.profiles[0].capability_verification.verified_at = NOW - timedelta(hours=2)
    outcome = router.route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CAPABILITY_VERIFICATION_STALE


def test_vision_task_requires_vision_before_provider_preflight():
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        make_config(), TaskRequest("vision", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CAPABILITY_UNKNOWN
    assert "vision" in outcome.message
    assert checker.calls == []


def test_disabled_provider_connection_blocks_routing():
    config = make_config()
    config.provider_connections[0].enabled = False
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        config, TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.CONNECTION_DISABLED
    assert checker.calls == []


def test_explicit_missing_profile_blocks_without_falling_back():
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        make_config(),
        TaskRequest("coding", workspace_id=WORKSPACE_ID, explicit_profile_id=UUID(int=999)),
        now=NOW,
    )
    assert outcome.error_code == RoutingErrorCode.PROFILE_NOT_FOUND
    assert checker.calls == []


def test_provider_checker_exception_is_reported_without_fallback():
    class RaisingChecker:
        def check_model(self, connection, model_id):
            raise RuntimeError("preflight unavailable")

    outcome = ProfileRouter(RaisingChecker()).route(
        make_config(), TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.error_code == RoutingErrorCode.PROVIDER_CHECK_FAILED
    assert outcome.message == "The provider/model preflight check failed."


def test_success_returns_exact_profile_connection_and_model():
    checker = FakeProviderChecker()
    outcome = ProfileRouter(checker).route(
        make_config(), TaskRequest("coding", workspace_id=WORKSPACE_ID), now=NOW
    )
    assert outcome.is_success
    assert outcome.profile.id == PROFILE_A
    assert outcome.connection.id == CONNECTION_ID
    assert checker.calls == [(CONNECTION_ID, "local-model:latest")]

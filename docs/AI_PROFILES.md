# AI profiles and task routing

## Status

**Design specification — not yet implemented.** This document defines the intended behavior for milestone 0.4. It is the acceptance reference for implementation; a profile screen or passing unit test alone does not mean the milestone is complete.

## Goals

- Let users choose a provider and exact model independently for each kind of work.
- Keep provider adapters, model metadata, user profiles, workspaces, and routing as separate concepts.
- Make local inference the default starting point while keeping optional cloud providers user-controlled.
- Detect capability mismatches before a request is sent.
- Never silently change the provider, model, privacy boundary, or expected billing behavior.
- Support built-in profile templates and user-created profiles without hard-coding provider-specific behavior into workspaces.

## Concepts and boundaries

- **Provider:** an integration/service/runtime, such as Ollama or a supported cloud API. It owns connection behavior and provider-specific request translation.
- **Model:** a provider-scoped model identifier plus metadata/capabilities that are known from the provider or explicitly configured and verified. Model names are not globally unique.
- **Profile:** a reusable user configuration that selects one provider and one model, plus supported generation settings and task constraints.
- **Workspace:** a user-facing work area, such as Everyday Assistant or CyberLab. A workspace can use one or more task profiles.
- **Task type:** the kind of operation being requested, such as general chat, coding, research, vision, or a background job.
- **Router:** resolves a task to the user's configured profile and validates availability/capabilities. It does not choose a different provider or model as a hidden fallback.

A profile must refer to a provider ID and provider-scoped model ID; it must not duplicate provider implementation logic. A workspace must not directly instantiate a provider adapter.

## Built-in profile templates

Auralith should offer these six initial templates. They are editable configurations, not guarantees that a suitable model is already installed or connected.

| Profile | Intended tasks | Important requirements |
|---|---|---|
| Everyday Assistant | General conversation, questions, planning, everyday help | Text generation; local provider preferred by default |
| CyberLab | CTF/lab learning, authorized security analysis, code/security review, findings and reports | Text initially; tool use only through separately permissioned and scoped workflows |
| Coding | Code explanation, generation, debugging, software engineering | Text; tool calling/structured output only when verified and needed |
| Research | Research synthesis, analysis, scientific and technical questions | Text; cite/ground external research through separately implemented retrieval tools |
| Vision | User-provided images and, in a later milestone, explicitly enabled screen/image analysis | Verified image/vision input support; screen access is not implied by selecting this profile |
| Background Tasks | User-approved longer-running work | Text initially; cancellation, progress, bounded execution, and explicit permissions |

Templates may initially be unconfigured. Auralith must show this state clearly and guide the user to select a provider/model. Do not imply a model is installed, connected, or capable until checked.

## Profile settings

Each profile may contain:

- Stable profile ID and user-editable display name.
- Template/type identifier (built-in template or custom).
- Selected provider ID and exact provider-scoped model ID.
- Enabled/disabled state and whether it is the default for its task type.
- Optional generation parameters such as temperature and output limit, only when supported by the selected provider/model.
- Optional context/request limits, bounded by provider/model limits; never advertise a higher limit than is verified.
- Required capabilities for the profile's intended tasks.
- Privacy/data-flow classification derived from the selected provider (local or external), shown to the user before external transmission.
- Credential reference/handle only; never store the API secret in the ordinary profile configuration.
- Creation/update metadata and schema version for safe migrations.

Do not expose a setting merely because another provider supports it. Unsupported settings should be hidden or clearly marked unavailable, not silently ignored.

## Routing rules and precedence

1. An explicit per-task user selection takes precedence.
2. Otherwise, use the profile explicitly assigned to that task type in the active workspace.
3. Otherwise, use the user's configured default profile for that task type.
4. If no valid assignment exists, stop and ask the user to configure/select a profile. Do not guess a provider.
5. Before dispatch, verify that the provider is configured and reachable as required, the selected model is available, and the model supports all required capabilities.
6. If validation fails, explain the exact problem and offer user-controlled actions (retry, configure, choose another profile, or cancel).
7. Never silently substitute another model/provider, send data to a cloud service, or incur provider charges.
8. A user-approved change applies only to the current task unless the user explicitly chooses to save it to the profile.

Routing must be deterministic and independently unit-testable. It must not infer capabilities from model names.

## Privacy, credentials, and permissions

- Local profiles must not transmit request content to a cloud provider.
- Before any external request, show which provider receives the data and what task content/context will be sent. Obtain the required user consent according to the application's privacy settings.
- Provider credentials are managed separately from profiles and stored in the operating-system credential store where available. Never place secrets in profile files, logs, crash reports, repository content, or UI diagnostics.
- Provide test-connection, disconnect, and remove-credential controls.
- A consumer subscription must not be represented as API access. Users manage provider accounts and billing directly with providers; Auralith does not collect payments or API billing details.
- A CyberLab profile does not grant authorization to test a target and does not grant access to screen, microphone, files, browser, or computer-control tools. Those permissions remain separate and task-scoped.

## Failure and recovery behavior

- Distinguish provider unavailable, authentication failure, model missing, capability mismatch, timeout, cancellation, rate limit, and provider-side errors where possible.
- Preserve the user's selected profile when a request fails.
- Do not automatically retry in a way that can duplicate consequential tool actions.
- A failed request must not be replayed through another provider without explicit user approval.
- Show whether a request was not sent, partially sent, completed, cancelled, or has an unknown outcome when that can be determined.
- Redact secrets from all error messages and logs.

## User experience requirements

- Provide a profile manager showing each profile's name, provider, model, connection/availability state, and local/cloud data-flow indicator.
- Allow users to edit, duplicate, create, disable, and delete custom profiles. Built-in templates may be reset to defaults; deleting a built-in template should not break workspace configuration.
- Allow users to assign profiles to workspace/task types and override the assignment for an individual task.
- Clearly distinguish an unconfigured profile from a configured but unavailable one.
- Explain why a model is unsuitable for a task, including the missing capability.
- Never show a green/ready state solely because a provider process responds if the selected model is absent or unusable.

## Acceptance criteria

Milestone 0.4 is not complete until automated tests and manual Windows checks verify all of the following:

1. The six built-in templates are present with stable identifiers and accurate descriptions.
2. A user can create, edit, duplicate, disable, and remove a custom profile without corrupting other profiles.
3. Profiles persist across application restarts and configuration schema migrations are tested.
4. Provider and model references are validated; unknown or stale references produce actionable errors.
5. Routing follows the precedence rules above and is deterministic.
6. An explicit task override does not unexpectedly rewrite the saved profile.
7. A missing provider, missing model, authentication error, timeout, or unavailable provider is reported without hidden fallback.
8. A capability mismatch blocks dispatch before request content is sent.
9. A local profile does not call a cloud adapter; a cloud profile displays the destination and follows consent rules.
10. Credentials are stored outside ordinary profile configuration and are absent from logs and test output.
11. Provider-specific generation settings are validated and unsupported settings are not silently ignored.
12. Existing Ollama chat behavior remains functional through the provider registry rather than a provider instantiated directly by the UI.
13. UI remains responsive during provider checks and model requests; cancellation and failure recovery are tested.
14. Tests use mocked providers and do not require downloading a model or making paid API calls.

## Implementation sequence

1. Finalize profile schema and validation in the core layer.
2. Add profile persistence and migrations.
3. Add deterministic routing and capability validation with unit tests.
4. Refactor the desktop UI to use the registry/router rather than constructing Ollama directly.
5. Add profile management and per-task assignment UI.
6. Add manual Windows acceptance checks and document known limitations.

Cloud provider adapters and CyberLab tool execution are separate milestones; this work must not imply either is already implemented.

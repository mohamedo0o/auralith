# AI profiles and task routing

## Status and authority

**Authoritative design specification — not yet implemented.** This document defines the intended behavior and acceptance reference for milestone 0.4. It supersedes the earlier proposal in [MODEL_PROFILE_DESIGN.md](MODEL_PROFILE_DESIGN.md), which is retained as a short historical pointer. A profile screen or passing unit test alone does not mean the milestone is complete.

## Goals

- Let users choose a provider connection and exact model independently for each kind of work.
- Keep provider adapters, configured provider connections, model metadata, profiles, workspaces, and routing as separate concepts.
- Make local inference the preferred starting point while keeping optional cloud providers user-controlled.
- Detect capability mismatches before a request is sent.
- Never silently change the provider, model, privacy boundary, or expected billing behavior.
- Support built-in profile templates and user-created profiles without hard-coding provider-specific behavior into workspaces.

## Concepts and boundaries

- **Provider adapter:** an integration/runtime implementation, such as Ollama or a supported cloud API adapter. It owns provider-specific connection and request translation.
- **Provider connection:** a configured instance of an adapter, including endpoint/configuration details and a reference to credentials stored separately. One adapter may have multiple connections.
- **Model:** an exact, provider-connection-scoped model identifier plus metadata and capability information. Model names are not globally unique and must not be guessed.
- **Profile:** a reusable user configuration selecting one provider connection and one model, plus supported generation settings and task constraints.
- **Workspace:** a user-facing work area, such as Everyday Assistant or CyberLab. Each workspace can have its own default profile and task-specific assignments.
- **Task type:** the kind of operation being requested, such as general chat, coding, research, vision, or a background job.
- **Assignment:** a mapping from a workspace and optionally a task type to a profile.
- **Router:** resolves a task using the precedence below and validates connection, model availability, and required capabilities. It does not choose a different provider or model as a hidden fallback.

A profile references a provider connection ID and provider-scoped model ID; it must not duplicate provider implementation logic. A workspace must not directly instantiate a provider adapter.

## Built-in profile templates

Auralith should offer these six initial templates. They are editable starting configurations, not guarantees that a suitable model is installed or connected.

| Profile | Intended tasks | Important requirements |
|---|---|---|
| Everyday Assistant | General conversation, questions, planning, everyday help | Text generation; local provider preferred by default |
| CyberLab | CTF/lab learning, authorized security analysis, code/security review, findings and reports | Text initially; tool use only through separately permissioned and scoped workflows |
| Coding | Code explanation, generation, debugging, software engineering | Text; tool calling/structured output only when verified and needed |
| Research | Research synthesis, analysis, scientific and technical questions | Text; cite/ground external research through separately implemented retrieval tools |
| Vision | User-provided images and, in a later milestone, explicitly enabled screen/image analysis | Verified image/vision input support; screen access is not implied by selecting this profile |
| Background Tasks | User-approved longer-running work | Text initially; cancellation, progress, bounded execution, and explicit permissions |

Templates may initially be unconfigured. Auralith must show this state clearly and guide the user to select a provider connection and model. Do not imply a model is installed, connected, or capable until checked.

## Profile settings and lifecycle

Each profile may contain:

- Stable profile ID and user-editable display name.
- Template/type identifier (built-in template or custom).
- Selected provider connection ID and exact provider-scoped model ID.
- Enabled/disabled state.
- Optional generation parameters such as temperature and output limit, only when supported by the selected provider/model.
- Optional context/request limits, bounded by provider/model limits; never advertise a higher limit than is verified.
- Required capabilities for the profile's intended tasks.
- Privacy/data-flow classification derived from the selected provider connection (local or external), shown to the user before external transmission.
- Credential reference/handle only; never store the API secret in ordinary profile configuration.
- Creation/update metadata and schema version for safe migrations.

Do not expose a setting merely because another provider supports it. Unsupported settings should be hidden or clearly marked unavailable, not silently ignored.

Users may create, edit, duplicate, disable, and delete custom profiles. A profile that is assigned as a workspace default or task-specific profile must be reassigned or have its assignment cleared before deletion. The UI must identify the affected assignments and make the required resolution clear. Built-in templates must remain recoverable; resetting a built-in template must not silently invalidate workspace assignments.

## Workspace defaults and deterministic routing

Each workspace has an optional default profile. A workspace may also assign profiles to individual task types. A global default is optional and is used only if the user explicitly configures one.

For every new task, resolve the profile in this exact order:

1. An explicit profile selected for the current task.
2. A profile assigned to the requested task type in the active workspace.
3. The active workspace's default profile.
4. The global default profile, but only if the user explicitly configured one.
5. If no valid profile applies, stop and ask the user to configure/select a profile. Do not guess a provider or model.

Additional routing rules:

- Resolve assignments only for the active workspace; do not inherit another workspace's assignments.
- A more specific task-type assignment takes precedence over that workspace's default.
- An explicit task selection applies to that task only. It does not rewrite a saved profile or assignment unless the user explicitly chooses to save the change.
- Changing an assignment affects future tasks; it must not silently reroute a task already in progress.
- Before dispatch, verify that the selected connection is configured and reachable as required, the selected model is available, and the model supports every capability required by the task.
- Capability values use three states: **supported**, **unsupported**, and **unknown**. Unknown must not be treated as supported for a workflow that depends on that capability.
- If validation fails, explain the exact problem and offer user-controlled actions (retry, configure, choose another profile, or cancel).
- Never silently substitute another model/provider, send data to a cloud service, or incur provider charges.
- Routing must be deterministic and independently unit-testable. It must not infer capabilities from model names.

## Capability model

Adapters and model records should report, where applicable:

- Text generation.
- Image/vision input.
- Tool/function calling.
- Structured output.
- Streaming.
- Context-window limit.
- Maximum output limit.
- Other provider-specific features only when explicitly represented and validated.

Each capability is **supported**, **unsupported**, or **unknown**. Capability information must come from reliable provider metadata, adapter validation, or explicitly labeled user configuration. Unknown capabilities must not be treated as supported for dependent workflows. Limits must be labeled unknown when not verified; do not invent values.

## Privacy, credentials, and permissions

- Local profiles must not transmit request content to a cloud provider.
- Before any external request, identify the selected provider, explain that content leaves the device, and describe the task content/context that will be sent. Obtain the required user consent under the application's privacy settings; a prior first-use notice alone must not be treated as blanket consent for materially different data flows.
- Cloud use must be opt-in and tied to an explicit user configuration/approval. No silent cloud fallback is permitted.
- Provider credentials are managed separately from profiles and stored in the operating-system credential store where available. Ordinary settings and profiles contain only credential references/handles.
- Never place secrets in logs, crash reports, repository content, UI diagnostics, or test output.
- Provide test-connection, disconnect, and remove-credential controls.
- A consumer subscription must not be represented as API access. Users manage provider accounts and billing directly with providers; Auralith does not collect or process provider payments, subscriptions, credits, card details, invoices, or refunds.
- A CyberLab profile does not grant authorization to test a target and does not grant access to screen, microphone, files, browser, or computer-control tools. Those permissions remain separate and task-scoped.

## Failure and recovery behavior

- Distinguish provider unavailable, authentication failure, model missing, capability mismatch, timeout, cancellation, rate limit, and provider-side errors where possible.
- Preserve the user's selected profile when a request fails.
- Do not automatically retry in a way that can duplicate consequential tool actions.
- A failed request must not be replayed through another provider without explicit user approval.
- Show whether a request was not sent, partially sent, completed, cancelled, or has an unknown outcome when that can be determined.
- Redact secrets from all error messages and logs.

## User experience requirements

The model settings area should separate:

1. **Providers:** add/test/disconnect provider connections and manage credentials.
2. **Profiles:** create/edit profiles and select a provider connection/model.
3. **Workspace assignments:** set workspace defaults and task-specific assignments, plus the optional global default.
4. **Capabilities:** show supported, unsupported, and unknown features and limits.
5. **Privacy:** explain local/cloud data flow and provide cloud-use controls.

Also:

- Show the active workspace and selected profile before sending a task.
- Clearly identify the provider at the point of use when a cloud connection is selected.
- Provide a profile manager showing each profile's name, provider connection, model, connection/availability state, and local/cloud data-flow indicator.
- Clearly distinguish an unconfigured profile from a configured but unavailable one.
- Explain why a model is unsuitable for a task, including the missing or unknown capability.
- Never show a green/ready state solely because a provider process responds if the selected model is absent or unusable.

## Acceptance criteria

Milestone 0.4 is not complete until automated tests and manual Windows checks verify all of the following:

1. The six built-in templates are present with stable identifiers and accurate descriptions.
2. A user can create, edit, duplicate, disable, and remove a custom profile without corrupting other profiles.
3. An assigned profile cannot be deleted until its workspace/task assignments are resolved; built-in templates can be reset safely.
4. Profiles and assignments persist across application restarts, and configuration schema migrations are tested.
5. Provider adapter and connection references, model references, and credentials are validated; unknown or stale references produce actionable errors.
6. Routing follows the exact precedence above: task override, workspace/task assignment, workspace default, explicitly configured global default, then ask.
7. Workspace defaults are independent; a profile/default in one workspace does not implicitly change another workspace.
8. An explicit task override does not unexpectedly rewrite a saved profile or assignment.
9. Missing connections, missing models, authentication errors, timeouts, and unavailable providers are reported without hidden fallback.
10. Unsupported or unknown required capabilities block dispatch before request content is sent.
11. A local profile does not call a cloud adapter; an external request identifies its provider and data flow and follows consent rules.
12. Credentials are stored outside ordinary profile configuration and are absent from logs and test output.
13. Provider-specific generation settings are validated and unsupported settings are not silently ignored.
14. Existing Ollama chat behavior remains functional through the provider registry/router rather than a provider instantiated directly by the UI.
15. UI remains responsive during provider checks and model requests; cancellation and failure recovery are tested.
16. Tests use mocked providers and do not require downloading a model or making paid API calls.

## Implementation sequence

1. Finalize profile, provider-connection, assignment, and capability schemas with validation.
2. Add versioned persistence and migrations.
3. Add deterministic routing and capability validation with unit tests.
4. Refactor the desktop UI to use the provider registry/router rather than constructing Ollama directly.
5. Add provider connection management, profile management, workspace defaults, task assignments, and optional global default UI.
6. Add manual Windows acceptance checks and document known limitations.

Cloud provider adapters and CyberLab tool execution are separate milestones; this work must not imply either is already implemented.

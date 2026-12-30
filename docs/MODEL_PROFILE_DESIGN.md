# Model profile system — design proposal

**Status:** Proposed design; not yet implemented.
**Scope:** First design milestone for user-controlled provider/model profiles and task routing.

## 1. Purpose

Auralith must let users choose where each AI task runs and which model handles it. The design must support local inference, official cloud APIs, and verified compatible endpoints without making any provider mandatory.

A profile is a reusable configuration. A task assignment determines which profile is selected for a workspace or task. Keeping these separate avoids coupling a workspace to one provider.

## 2. Core concepts

- **Provider adapter:** Implements the common Auralith interface for a provider/runtime, such as Ollama or a cloud API.
- **Provider connection:** A configured instance of an adapter, including a base URL where applicable and a reference to a credential stored outside ordinary settings.
- **Model:** A provider-specific model identifier and metadata. Model identifiers are not guessed or assumed to be available.
- **Model profile:** A user-editable configuration that selects one provider connection and one model, with optional generation settings and declared capability requirements.
- **Workspace:** Auralith area such as Everyday Assistant or CyberLab.
- **Task type:** A category of work within a workspace, such as chat, code review, research, vision, or background work.
- **Assignment:** A mapping from a workspace/task pair to a model profile.

## 3. Initial profile templates

Auralith may offer empty setup templates for:
- Everyday Assistant
- CyberLab
- Coding
- Research
- Vision
- Background tasks

These are templates, not claims that a particular model is installed or capable. Users may create, rename, duplicate, edit, and delete profiles. A profile currently in use must be reassigned before deletion.

No model name, cloud provider, paid service, or API key is mandatory. Local inference should be clearly presented as an option and the preferred default where practical.

## 4. Proposed profile fields

Each profile contains:

| Field | Purpose |
|---|---|
| Profile ID | Stable internal identifier |
| Display name | User-editable name |
| Provider connection ID | Reference to a configured provider instance |
| Model ID | Exact identifier returned by the provider or entered and verified by the user |
| Generation settings | Optional supported settings such as temperature and output limit |
| Capability requirements | Features this profile is expected to support for its assigned tasks |
| Enabled state | Allows a profile to be temporarily disabled without deleting it |

Profiles must not contain API secrets. Provider credentials belong in the operating-system credential store where available; ordinary application settings contain only a credential reference.

Provider-specific settings must be validated by the adapter. Auralith must not silently ignore an unsupported setting.

## 5. Capability model

Capabilities should use three states: **supported**, **unsupported**, and **unknown**.

Initial capability dimensions:
- Text generation
- Image/vision input
- Tool/function calling
- Structured output
- Streaming
- Context-window limit, when known
- Maximum output limit, when known

A model name alone is never evidence of capability. Capability information should come from reliable provider metadata, adapter validation, or an explicitly labeled user configuration. Unknown capabilities must not be treated as supported for workflows that depend on them.

When a task requires an unsupported or unknown capability, Auralith should explain the mismatch and let the user choose another profile or explicitly change the task. It must not silently switch models.

## 6. Assignment and selection rules

Assignments map a workspace and optional task type to a profile.

Proposed selection precedence:
1. Explicit profile selected for the current task.
2. Profile assigned to that task type within the active workspace.
3. Default profile assigned to the active workspace.
4. Global default profile, only if the user has configured one.

If no applicable profile exists, Auralith asks the user to configure or select one. It must not pick a provider on the user's behalf.

A missing model, disconnected provider, authentication failure, unsupported capability, or provider error must not trigger automatic fallback. The user must explicitly choose a different profile before another provider is used.

Changing a profile assignment affects future tasks; it must not silently reroute a task already in progress.

## 7. Privacy and cloud disclosure

- Local and cloud provider connections must be visibly distinguished.
- Before a profile sends content to a cloud provider for the first time, Auralith must clearly identify the provider and explain that task content will leave the device.
- Cloud use must be opt-in and tied to an explicit user configuration/approval.
- No silent cloud fallback, provider switching, or unexpected API usage is permitted.
- The user must be able to inspect, disconnect, and remove provider connections.
- API keys must never be written to profile files, source control, diagnostic logs, or crash reports.
- Auralith does not collect or process provider payments, subscriptions, credits, payment cards, invoices, or refunds. Users pay providers directly.

## 8. User interface direction

The model settings area should separate:
1. **Providers:** Add/test/disconnect provider connections and manage credentials.
2. **Profiles:** Create/edit profiles and select a provider/model.
3. **Workspace assignments:** Assign profiles to workspace defaults and task types.
4. **Capabilities:** Show verified, unsupported, and unknown features and limits.
5. **Privacy:** Explain local/cloud data flow and provide controls for cloud use.

The active workspace and selected profile should be visible before sending a task. If a task uses a cloud provider, the provider identity should be visible at the point of use.

## 9. Persistence and reliability

- Store non-secret settings in a versioned application configuration format.
- Store credentials separately using the operating-system credential store where available.
- Validate configuration on load; handle missing providers, removed models, malformed settings, and migrations without crashing.
- Do not overwrite a user's configuration when a provider becomes unavailable.
- Make profile and assignment changes explicit and reversible.
- Keep provider calls behind the adapter interface so the UI does not depend directly on a specific provider.

## 10. Acceptance criteria for implementation

The profile/routing milestone is not complete until automated tests demonstrate:
- Multiple profiles can reference different provider connections and model IDs.
- Workspace and task assignments resolve using the documented precedence.
- Explicit task selection overrides assignments only for that task.
- No profile or assignment silently falls back to another provider/model.
- Missing providers, models, credentials, and required capabilities produce actionable errors.
- Unknown capabilities are not treated as supported.
- Cloud use is opt-in and the selected provider is disclosed before content is sent.
- Secrets are not present in ordinary settings, logs, test output, or repository files.
- Configuration survives application restart and handles invalid/older configuration safely.
- Existing Ollama chat behavior remains functional through the provider abstraction.

## 11. Deliberately out of scope for this design stage

This document does not implement profiles, cloud adapters, credential storage, routing, or new workspaces. It does not promise support for every provider or model. Those require separate implementation and compatibility tests.

## 12. Decisions to confirm before implementation

This proposal uses a global default only when the user explicitly configures one, and otherwise requires a workspace/task assignment or explicit selection. No automatic fallback is allowed.

Profile templates are suggested starting points; users remain free to create any number of profiles and name them as they wish.

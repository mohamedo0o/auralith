# Model providers

Auralith is provider-independent by design. Users choose local models or configure cloud providers, and may assign different models to different profiles and workspace/task types. No provider or model is mandatory.

## Separate concepts

- **Provider adapter:** an integration/runtime implementation, such as Ollama or a supported cloud API.
- **Provider connection:** a configured instance of an adapter, with connection settings and a reference to credentials stored separately. One adapter may have multiple connections.
- **Model:** an exact, provider-connection-scoped model identifier and metadata reported by the provider or explicitly configured and verified.
- **Profile:** a reusable user configuration selecting one provider connection/model pair and supported settings. A profile is independent of a workspace and can be shared across multiple workspaces.
- **Workspace:** a user-facing area such as Everyday Assistant or CyberLab, with its own optional default profile and task-specific assignments.
- **Task type:** the kind of work being performed, such as general chat, coding, research, vision, or a background job.
- **Router:** resolves a task using explicit profile selection and workspace assignments, then validates availability/capabilities before dispatch.

The UI and workspaces must not instantiate provider adapters directly. Provider-specific request handling stays behind the provider interface and registry.

## Built-in profile templates

The initial profile templates are:
- Everyday Assistant — general conversation and everyday help.
- CyberLab — cybersecurity learning and authorized security analysis.
- Coding — programming and software engineering.
- Research — research synthesis and technical/scientific analysis.
- Vision — image understanding; does not itself grant screen-capture permission.
- Background Tasks — bounded, user-approved longer-running work.

Users may create custom profiles. Each profile independently selects its provider connection and provider-scoped model. A profile may be assigned as the default or to task types in multiple workspaces; assignments reference the same profile rather than creating copies. Changing one workspace's assignment does not change another's. Editing or disabling a shared profile affects every assignment referencing it, so the UI must show those affected workspaces. See [AI profiles and task routing](AI_PROFILES.md) for the authoritative design and acceptance criteria.

## Provider categories

- **Local inference:** the first integration is Ollama. Other local runtimes may be added through adapters.
- **Official cloud APIs:** provider-specific adapters for services supported by Auralith.
- **Compatible endpoints:** OpenAI-compatible or other documented API formats where endpoint compatibility is verified.
- **Community adapters:** additional providers may be contributed and reviewed.

Auralith will maintain a provider integration list, not claim that every model from every company is automatically compatible. Provider names, model IDs, API features, and pricing can change. Availability must be checked against current provider documentation and the user's account.

## Capability detection

Adapters should report capabilities and limitations, including text generation, vision, tool calling, structured output, streaming, context limits, and supported request formats. Each capability must be represented as supported, unsupported, or unknown. Do not infer capabilities from a model name. Unknown capabilities are not sufficient for workflows that require them. The router validates the selected model's capabilities before sending a request and explains mismatches without silently choosing another model.

## Routing and failure behavior

The authoritative routing order is:

1. Explicit profile selected for the current task.
2. Profile assigned to the task type in the active workspace.
3. Default profile of the active workspace.
4. Global default profile, only if the user explicitly configured one.
5. Otherwise, ask the user to configure/select a profile.

Workspace defaults are independent; assignments do not implicitly carry between workspaces. Profiles may be shared, but workspace assignment changes are local to the workspace being edited. Never silently fall back to another model/provider or send content to a cloud service. Preserve the selected profile on failure and explain provider, model, authentication, timeout, rate-limit, cancellation, and capability errors where possible. A user-approved provider/model change applies only to the current task unless the user explicitly saves it.

## Bring your own key (BYOK)

For cloud APIs, users create their own provider account and supply their own API key. Auralith does not sell API access or bundle provider usage into a paid Auralith plan.

- Users pay providers directly under the provider's own terms.
- Auralith does not collect or process API payments, payment cards, subscriptions, credits, invoices, or refunds.
- Where practical, the UI may link to official provider account, API-key, pricing, and billing pages.
- Auralith may show provider-returned usage or clearly labeled estimates, but does not guarantee charges or replace the provider's billing dashboard.
- A ChatGPT or other consumer subscription must never be represented as automatically including API access.

## Credential handling

Use the operating-system credential store where available. Profiles and ordinary settings store credential references/handles only, never raw secrets. Never commit API keys, include them in diagnostic logs, or expose them in crash reports. Provide controls to test a connection, revoke/remove a saved key, and disconnect a provider.

## Local-first privacy

Local inference should be the preferred option where practical. Before any external request, identify the selected provider and the content/context that will be transmitted, and obtain consent under the application's privacy settings. A local profile must not transmit request content to a cloud provider. No silent cloud fallback is permitted.

## First integration

Ollama is the first implemented provider integration. The current desktop integration is an early step, not the completed profile/router milestone. Future profile and routing work must preserve testability without requiring model downloads or paid API calls.

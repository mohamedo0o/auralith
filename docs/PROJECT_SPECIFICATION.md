# Project specification

## Mission

Build an open-source, voice-first desktop assistant that can interpret requests, observe the active screen with explicit user permission, operate real applications through visible actions, verify outcomes, and communicate naturally. Auralith also provides an optional cybersecurity workspace for education and authorized security work.

## Initial platform

- Windows 11 first; cross-platform support is a later goal.
- Python 3.11+ application foundation.
- Local model execution is the default design target; cloud providers are optional and user-configured.
- MIT-licensed open-source project.

## Product workspaces

### Everyday Assistant

Chat, voice, user-enabled screen understanding, visible computer interaction, browser and desktop workflows, and background text tasks.

### CyberLab

A separate workspace for:
- Cybersecurity learning, labs, and CTF exercises.
- Authorized web application and API security assessments.
- Vulnerability research, code review, and secure coding guidance.
- Analysis and interpretation of security-tool findings.
- Test planning, evidence organization, remediation guidance, and professional reports.

CyberLab is an assistant and workflow environment, not a promise that an AI model can reliably discover every vulnerability. Findings must be validated; reports must distinguish confirmed issues, likely issues, and unverified hypotheses.

CyberLab must support clearly scoped, authorized testing. Users must identify the systems and boundaries they are permitted to assess. High-impact actions require explicit confirmation. The system must not assist unauthorized access, credential theft, stealth, persistence, destructive activity, or attacks against third-party systems. CTFs and intentionally vulnerable labs are supported learning environments.

CyberLab has no automatic access to the Everyday Assistant's screen, microphone, files, or computer-control tools. Any shared capability must be separately granted for a specific task and scope.

## AI profiles, providers, and routing

Auralith separates providers, models, profiles, workspaces, and task routing. See [AI profiles and task routing](AI_PROFILES.md) for the normative milestone 0.4 design and acceptance criteria.

The six initial built-in profile templates are:
- **Everyday Assistant:** general conversation and everyday help.
- **CyberLab:** cybersecurity learning and authorized security analysis.
- **Coding:** programming and software engineering.
- **Research:** research synthesis and technical/scientific analysis.
- **Vision:** image understanding; screen observation remains separately permission-gated.
- **Background Tasks:** bounded, user-approved longer-running work.

Users may create custom profiles and independently select a provider and provider-scoped model for each profile. Profiles are assigned to workspace/task types, with an optional per-task override. The router must follow explicit user configuration, validate model availability and capabilities before dispatch, and never silently switch providers/models or transmit data to a cloud service.

Local inference is the default design target. Optional official cloud APIs and compatible custom endpoints are opt-in. Providers must report verified capabilities and limitations; do not infer capabilities from model names.

## Model and provider freedom

Auralith must not be locked to one AI company, provider, or model. Users choose the provider and model independently for each workspace or task profile, subject to actual provider/model capabilities.

Planned provider categories:
- Local inference, initially through Ollama.
- Official cloud APIs from supported providers.
- OpenAI-compatible API endpoints and other custom endpoints where technically compatible.
- Additional adapters contributed and reviewed by the community.

The application must not claim that every model from every company is automatically compatible. Provider names, model IDs, API features, and pricing can change. Availability must be checked against current provider documentation and the user's account.

## User-owned provider accounts and billing

Auralith will not act as a payment intermediary for model providers:
- No collection or processing of users' API payments, provider subscriptions, or payment-card details.
- Users create and manage accounts directly with their chosen provider.
- Where practical, Auralith may link to the provider's official account, API-key, pricing, and billing pages.
- Users supply their own provider credentials (BYOK); API charges, invoices, credits, refunds, and subscriptions remain between the user and provider.
- Auralith may display usage information or estimates when supported, but must not present estimates as provider invoices or guarantee prices.
- Local models do not require API billing; users remain responsible for their own hardware and operating costs.

API keys must be stored using an appropriate operating-system credential store where available, excluded from source control, and redacted from logs. Users must be able to remove credentials and disconnect providers.

## Functional areas

1. Desktop interface, workspaces, and session controls.
2. Agent orchestration, task planning, execution state, and verification.
3. Provider adapters, model catalog, user-selected profiles, and task routing.
4. Screen capture and visual interpretation.
5. Speech input, speech output, language handling, and customizable wake phrases.
6. Permission-gated mouse, keyboard, accessibility, and application control.
7. Browser automation.
8. CyberLab workflows for scoped security learning, testing, analysis, and reporting.
9. Scientific tools with independently checkable calculations.
10. Audit logs, recovery, privacy controls, and user-controlled memory.

## Custom wake phrase requirements (planned)

- Users can enter their own preferred assistant name; the product must not be limited to a fixed built-in list.
- Users can independently enable either or both activation forms: the name alone (for example, “Jarvis”) and “Hey” followed by the chosen name (for example, “Hey Jarvis”).
- Provide a way to test the configured phrase and adjust detection sensitivity where the selected engine supports it.
- Prefer on-device recognition so wake-word detection can work offline and microphone audio need not be sent to a cloud service.
- Evaluate English and Egyptian Arabic pronunciation, different accents, false activations, missed detections, CPU/RAM use, and wake latency.
- Arbitrary user-entered names are a design goal, not a guaranteed capability of every wake-word engine. Select an implementation only after a prototype demonstrates acceptable recognition; document any training/setup limitations.
- Wake-word listening must have a clear user-visible status and an easy disable control. Do not imply that this feature is implemented until it has been built and tested.

## Non-functional requirements

- No silent or hidden computer actions.
- Explicit indicators for microphone and screen observation.
- Explicit scope and authorization checks for security testing.
- User approval before destructive, financial, account, or otherwise consequential actions.
- No silent provider changes or unexpected cloud disclosure.
- Secrets and private user data must never be committed.
- Components should be replaceable and testable in isolation.
- The application must clearly distinguish completed, failed, and unverified work.

## Out of scope for the first scaffold

Training a general-purpose foundation model, claiming frontier-agent parity, unrestricted autonomous operation, and always-on recording are not initial deliverables.

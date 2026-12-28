# Architecture

Auralith will use a modular, capability-based architecture. This document describes intended boundaries; it does not claim these modules are implemented yet.

## High-level flow

User request → selected workspace and task profile → intent and context → plan → permission and scope checks → select configured model/provider → execute bounded work → verify → recover or report.

## Components

- **UI:** PySide6 desktop shell, workspaces, session controls, status, and activity log.
- **Core:** task lifecycle, planner, context, permission policy, and verification.
- **Provider registry:** discover/configure provider adapters and their supported capabilities.
- **Model profiles and router:** user-defined model choices per workspace/task; route only according to explicit user settings.
- **Local inference:** initially Ollama, behind the same provider contract as cloud adapters.
- **Cloud adapters:** optional official APIs and compatible custom endpoints, opt-in and user-configured.
- **Credentials:** operating-system credential store where available; never expose secrets in logs or repository files.
- **Vision:** opt-in screen capture, frame sampling, change detection, and visual context.
- **Voice:** replaceable speech-to-text, text-to-speech, language, and wake-word adapters.
- **Computer:** Windows accessibility/UI Automation first; coordinate-based input only where appropriate.
- **Browser:** isolated Playwright workflows with explicit boundaries.
- **CyberLab:** separate workspace and task policy for CTF/lab learning, scoped web/API assessment, source review, findings triage, and reporting.
- **Science:** deterministic tools such as SymPy, NumPy, and SciPy, with unit tests and result checks.

## Provider and model contract

Each adapter should expose:
- Provider identity and connection/configuration status.
- Model identifiers and metadata only when known from the provider or user configuration.
- Supported capabilities (text, vision, tool calls, structured output, streaming) and relevant limits.
- Timeout, cancellation, retry, and error behavior.
- Usage/cost metadata only when the provider returns it reliably.

Do not infer a model's capabilities from its name. Verify compatibility before enabling a feature. Provider/model catalogs may change; avoid hard-coding unverified model names as guaranteed availability.

The router must not silently fall back to another provider. If the selected model is unavailable or lacks a required capability, explain the limitation and ask before switching or sending data elsewhere.

## User-owned billing and credentials

Auralith does not process payments or manage provider subscriptions. Users sign up and pay providers directly, then configure their own API credentials. Auralith may link to official provider account, API-key, pricing, or billing pages. API usage remains subject to the provider's terms and billing.

Store keys in the operating-system credential store where available, redact them from logs, and provide disconnect/removal controls. Never ask for payment-card details.

## CyberLab trust boundaries

CyberLab is separated from everyday desktop automation. Its default permissions do not include screen observation, arbitrary local-file access, microphone access, or mouse/keyboard control. A security task must declare its authorized targets and scope. Testing tools operate only within that scope; out-of-scope targets and consequential actions are blocked or require explicit review. Keep an audit trail of the selected scope, actions, evidence, and results.

Model output and scanner output are untrusted data. Treat findings as hypotheses until verified. Do not execute discovered payloads, scripts, or binaries merely because a model or report recommends doing so.

## Design constraints

- Keep provider-specific code behind interfaces.
- Treat model output as untrusted suggestions, not executable authority.
- Validate every tool argument against a schema and permission policy.
- Limit actions, observe after actions, and stop on ambiguity or unexpected state.
- Keep credentials outside the repository and logs.
- Clearly label planned, implemented, and experimentally validated capabilities.

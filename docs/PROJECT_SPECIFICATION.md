# Project specification

## Mission

Build an open-source, voice-first desktop assistant that can interpret requests, observe the active screen with explicit user permission, operate real applications through visible actions, verify outcomes, and communicate naturally.

## Initial platform

- Windows 11 first; cross-platform support is a later goal.
- Python 3.11+ application foundation.
- Local model execution is the default design target; cloud providers are optional adapters.

## Functional areas

1. Desktop interface and session controls.
2. Agent orchestration, task planning, and execution state.
3. Model-provider abstraction and routing.
4. Screen capture and visual interpretation.
5. Speech input, speech output, language handling, and optional wake-word detection.
6. Permission-gated mouse, keyboard, accessibility, and application control.
7. Browser automation.
8. Scientific tools with independently checkable calculations.
9. Verification, recovery, audit logs, and user-controlled memory.

## Non-functional requirements

- No silent or hidden computer actions.
- Explicit indicators for microphone and screen observation.
- User approval before destructive, financial, account, or otherwise consequential actions.
- Secrets and private user data must never be committed.
- Components should be replaceable and testable in isolation.
- The application must clearly distinguish completed, failed, and unverified work.

## Out of scope for the first scaffold

Training a general-purpose foundation model, claiming frontier-agent parity, unrestricted autonomous operation, and always-on recording are not initial deliverables.

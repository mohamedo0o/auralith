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
5. Speech input, speech output, language handling, and customizable wake phrases.
6. Permission-gated mouse, keyboard, accessibility, and application control.
7. Browser automation.
8. Scientific tools with independently checkable calculations.
9. Verification, recovery, audit logs, and user-controlled memory.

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
- User approval before destructive, financial, account, or otherwise consequential actions.
- Secrets and private user data must never be committed.
- Components should be replaceable and testable in isolation.
- The application must clearly distinguish completed, failed, and unverified work.

## Out of scope for the first scaffold

Training a general-purpose foundation model, claiming frontier-agent parity, unrestricted autonomous operation, and always-on recording are not initial deliverables.

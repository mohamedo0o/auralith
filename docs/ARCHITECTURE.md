# Architecture

Auralith will use a modular, capability-based architecture. This document describes intended boundaries; it does not claim these modules are implemented yet.

## High-level flow

User request → intent and context → plan → permission checks → observe → execute one bounded action → observe again → verify → recover or report.

## Components

- **UI:** PySide6 desktop shell, session controls, status, and activity log.
- **Core:** task lifecycle, planner, context, permission policy, and verification.
- **AI providers:** common interface for local inference (initially via Ollama) and optional cloud adapters.
- **Vision:** opt-in screen capture, frame sampling, change detection, and visual context.
- **Voice:** replaceable speech-to-text, text-to-speech, language, and wake-word adapters.
- **Computer:** Windows accessibility/UI Automation first; coordinate-based input only where appropriate.
- **Browser:** isolated Playwright workflows with explicit boundaries.
- **Science:** deterministic tools such as SymPy, NumPy, and SciPy, with unit tests and result checks.

## Design constraints

- Keep provider-specific code behind interfaces.
- Treat model output as untrusted suggestions, not executable authority.
- Validate every tool argument against a schema and permission policy.
- Limit actions, observe after actions, and stop on ambiguity or unexpected state.
- Keep credentials outside the repository and logs.

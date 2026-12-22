# Privacy

Auralith is intended to be local-first, but local execution does not automatically make every workflow private. Screen content, microphone audio, files, and prompts may contain sensitive information.

## Planned safeguards

- Screen and microphone access are off until the user starts the relevant session.
- Show a persistent, understandable indicator while capture or listening is active.
- Provide immediate pause and stop controls.
- Do not retain raw screen frames or audio by default.
- Explain what data is sent when an optional cloud provider is enabled.
- Keep logs minimal and allow users to inspect and clear local session history.
- Never upload data without an explicit user-initiated workflow and clear disclosure.

These are product requirements; implementation and testing are still pending.

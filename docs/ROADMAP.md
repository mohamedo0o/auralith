# Roadmap

All milestones are goals and may change based on testing and contributor capacity. Checkboxes indicate project status, not aspirations; do not mark a capability complete until its acceptance tests pass.

- [x] 0.1 — Establish repository, package metadata, project principles, and smoke test.
- [ ] 0.2 — Minimal PySide6 desktop shell and configuration.
- [ ] 0.3 — Provider foundation: common adapter contract, local Ollama connection, mocked tests, connection errors, and capability reporting.
- [ ] 0.4 — User-controlled model profiles and routing: choose provider/model per workspace or task; no silent provider fallback.
- [ ] 0.5 — Bring-your-own-key cloud adapters: secure credential storage, opt-in data-flow disclosure, official provider links, and user-owned billing (Auralith does not process provider payments).
- [ ] 0.6 — User-triggered screen capture and visual context.
- [ ] 0.7 — Permission-gated visible computer interaction.
- [ ] 0.8 — Browser workflows with Playwright.
- [ ] 0.9 — Voice input/output and language selection.
- [ ] 0.10 — Customizable wake phrases: users can enter an assistant name and enable either or both “name” and “Hey + name” activation forms. Evaluate local/offline recognition, Egyptian Arabic and English pronunciation, false activations, latency, and support for arbitrary names.
- [ ] 0.11 — Scientific tools and calculation verification.
- [ ] 0.12 — CyberLab foundation: separate workspace, authorization/scope declaration, audit trail, and safe CTF/lab workflows.
- [ ] 0.13 — CyberLab web/API assessment assistance, source-code review, findings triage, evidence handling, remediation guidance, and reporting.
- [ ] 0.14 — Background task execution, recovery, privacy review, and Windows packaging.
- [ ] 1.0 — Stable release only after documented acceptance tests.

## CyberLab acceptance direction

Before any real-world testing integration is called ready, test scope enforcement, out-of-scope target blocking, confirmation for consequential actions, audit logging, and safe handling of untrusted tool/model output. Validate findings before labeling them confirmed.

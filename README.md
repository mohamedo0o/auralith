# Auralith

**An open-source hybrid AI desktop assistant.**

Auralith is an early-stage project exploring a voice-first desktop assistant that can understand a user's intent, observe the active screen with permission, operate applications through visible and auditable actions, and verify the results.

The initial target is **Windows 11**. The architecture is intended to support local models by default, with optional cloud providers.

> **Development status:** Pre-alpha. This repository is the project foundation, not a working JARVIS-like assistant yet. Features in the roadmap are goals, not current capabilities.

## Project goals

- Local-first AI with replaceable model providers.
- Screen understanding during an explicitly enabled session.
- Visible computer interaction with permission checks.
- Natural English and Egyptian Arabic voice interaction.
- Browser and desktop-app workflows.
- Tool-assisted mathematics, physics, and chemistry, with verification.
- Clear activity logs, privacy controls, and honest reporting when an action fails.

## Principles

1. Complete tasks rather than merely describe steps.
2. Verify outcomes instead of assuming actions succeeded.
3. Make computer actions visible and auditable.
4. Ask before destructive or consequential actions.
5. Recover safely from errors and report uncertainty.
6. Keep private data and credentials out of source control.

## Hardware and software

The first development target is Windows 11 with Python 3.11 or newer. Local model performance depends heavily on the selected model and available memory/VRAM. Auralith will not require users to train a foundation model.

## Planned architecture

The application is being developed as independent components for the desktop UI, agent orchestration, model providers, vision, voice, computer interaction, browser automation, and scientific tools. See [Architecture](docs/ARCHITECTURE.md) and [Project specification](docs/PROJECT_SPECIFICATION.md).

## Getting started

This repository currently contains the project scaffold. Installation and runnable features will be documented as they become available. For contributors setting up the development environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```

The initial application entry point is:

```powershell
python -m auralith
```

## Privacy and safety

Screen capture, microphone access, file access, and computer control are sensitive capabilities. They must be opt-in, clearly indicated, and controllable by the user. Never commit API keys, tokens, private screen captures, recordings, or personal data. Read [Privacy](docs/PRIVACY.md) and [Security model](docs/SECURITY_MODEL.md).

## Roadmap

See [ROADMAP.md](docs/ROADMAP.md). The project will be built incrementally, with testable milestones. No claim of parity with commercial frontier agents is made.

## Contributing

Contributions, bug reports, and thoughtful design feedback are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md) before participating.

## License

Auralith is intended to be released under the MIT License. See [LICENSE](LICENSE).

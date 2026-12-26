# Auralith

**An open-source hybrid AI desktop assistant.**

Auralith is an early-stage Windows desktop assistant project. Its long-term goal is to combine local-first AI, permission-based screen understanding, visible computer interaction, voice, browser workflows, and verified task execution.

> **Development status:** Pre-alpha. The first desktop interface is now available; AI model integration and the other assistant capabilities are not implemented yet.

## Current desktop preview

The initial PySide6 desktop shell includes a dark hybrid dashboard/chat layout, navigation, a message composer, and explicit notices when planned features are not yet available. Messages are not sent to an AI model in this milestone.

## Install and run on Windows

Use Python 3.11 or newer:

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev,desktop]"
pytest
python -m auralith
```

If you already created the environment, activate it and run:

```powershell
pip install -e ".[desktop]"
python -m auralith
```

## Project goals

- Local-first AI with replaceable model providers and optional cloud providers.
- Screen understanding during an explicitly enabled session.
- Visible computer interaction with permission checks and verification.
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

## Architecture and roadmap

See [Architecture](docs/ARCHITECTURE.md), [Project specification](docs/PROJECT_SPECIFICATION.md), and [Roadmap](docs/ROADMAP.md). Features on the roadmap are goals, not current capabilities. No claim of parity with commercial frontier agents is made.

## Privacy and safety

Screen capture, microphone access, file access, and computer control are sensitive capabilities. They must be opt-in, clearly indicated, and controllable by the user. Never commit API keys, tokens, private screen captures, recordings, or personal data. Read [Privacy](docs/PRIVACY.md) and [Security model](docs/SECURITY_MODEL.md).

## Contributing

Contributions, bug reports, and thoughtful design feedback are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## License

MIT. See [LICENSE](LICENSE).

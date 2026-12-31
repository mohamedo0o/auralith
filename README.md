# Auralith

**An open-source hybrid AI desktop assistant.**

Auralith is an early-stage Windows desktop assistant project. Its long-term goal is to combine local-first AI, user-selected model providers, permission-based screen understanding, visible computer interaction, voice, browser workflows, verified task execution, and a dedicated cybersecurity workspace.

> **Development status:** Pre-alpha. The desktop app includes an Ollama connection check, local model selection, asynchronous chat wiring, and a user-confirmed model installer. The installer offers four recommended Ollama models and requires confirmation before downloading; it does not download anything automatically. Cloud providers and the other assistant capabilities are not implemented yet.

## Current desktop preview

The PySide6 desktop app includes a dark dashboard/chat layout, navigation, an Ollama connection status, model picker, persistent local conversation history (SQLite), and a message composer. Successful user/assistant exchanges are saved locally in SQLite and can be reopened, renamed, or deleted from History. Provider requests run in a background thread so they do not block the interface. Use **Install model** to choose one of four recommended Ollama models and confirm before the download starts. The installer displays Ollama progress and offers cancellation; cancellation is checked between streamed response lines, so a network read already in progress may take until the provider timeout to return. Auralith does not download models automatically. The current chat integration supports local Ollama models only.

## Project direction

- **Your model, your choice:** local models, supported cloud APIs, and compatible custom endpoints.
- **Different models for different work:** configure separate choices for everyday chat, CyberLab, coding, research, and background tasks.
- **No provider lock-in:** Auralith does not require one AI company or model.
- **Bring your own API key:** users create provider accounts and configure their own credentials.
- **No payment intermediary:** users pay AI providers directly. Auralith does not process API payments, subscriptions, credits, or card details.
- **CyberLab:** a planned workspace for security learning, CTFs, authorized web/API testing, vulnerability research, code review, and reporting.
- **Local-first privacy:** no silent cloud fallback; users should know which provider receives each request.

## Install and run on Windows

Use Python 3.11 or newer:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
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

## Principles

1. Complete tasks rather than merely describe steps.
2. Verify outcomes instead of assuming actions succeeded.
3. Make computer actions visible and auditable.
4. Ask before destructive or consequential actions.
5. Require clear authorization and scope for security testing.
6. Never silently switch providers or send data to a cloud service.
7. Recover safely from errors and report uncertainty.
8. Keep private data and credentials out of source control.

## Architecture and roadmap

See [Architecture](docs/ARCHITECTURE.md), [Project specification](docs/PROJECT_SPECIFICATION.md), [Model providers](docs/MODEL_PROVIDERS.md), and [Roadmap](docs/ROADMAP.md). Features on the roadmap are goals, not current capabilities. No claim of parity with commercial frontier agents is made.

## Privacy and security

Screen capture, microphone access, file access, computer control, and security testing are sensitive capabilities. They must be opt-in, clearly indicated, scoped, and controllable by the user. Never commit API keys, tokens, private screen captures, recordings, or personal data. Read [Privacy](docs/PRIVACY.md) and [Security model](docs/SECURITY_MODEL.md).

## Contributing

Contributions, bug reports, and thoughtful design feedback are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## License

MIT. See [LICENSE](LICENSE).

# Contributing

Thanks for your interest in Auralith. The project is in its earliest scaffold stage, so discuss large architectural changes in an issue before investing substantial work.

## Development setup

Use Python 3.11 or newer:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```

## Pull requests

- Keep changes focused and explain the user-visible behavior.
- Add or update tests for behavior changes.
- Run `pytest` and `ruff check .` before opening a PR.
- Do not include credentials, personal data, screen captures, audio, or machine-specific configuration.
- Document platform limitations and manual test steps.

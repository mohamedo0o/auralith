"""Auralith application entry point."""

from __future__ import annotations


def main() -> int:
    """Launch the desktop UI, or explain how to install its optional dependency."""
    try:
        from auralith.ui.window import MainWindow, create_application
    except ImportError as exc:
        if exc.name and exc.name.startswith("PySide6"):
            print("Auralith desktop dependencies are missing.")
            print('Install them with: python -m pip install -e ".[desktop]"')
            return 2
        raise

    app = create_application()
    window = MainWindow()
    window.show()
    return app.exec()

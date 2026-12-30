"""Auralith application entry point."""

from __future__ import annotations


def main() -> int:
    """Launch the desktop UI, or explain how to install its optional dependency."""
    try:
        from PySide6.QtWidgets import QMessageBox

        from auralith.config import ConfigLoadError, ConfigSaveError
        from auralith.ui.window import MainWindow, create_application
    except ImportError as exc:
        if exc.name and exc.name.startswith("PySide6"):
            print("Auralith desktop dependencies are missing.")
            print('Install them with: python -m pip install -e ".[desktop]"')
            return 2
        raise

    app = create_application()
    try:
        window = MainWindow()
    except (ConfigLoadError, ConfigSaveError) as exc:
        QMessageBox.critical(
            None,
            "Auralith configuration error",
            f"Auralith could not safely load or save its configuration. "
            f"No existing configuration was overwritten.\n\n{exc}",
        )
        return 3
    window.show()
    return app.exec()

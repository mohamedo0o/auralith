from auralith import __version__


def test_package_has_development_version() -> None:
    assert __version__ == "0.1.0.dev0"


def test_desktop_module_is_in_package() -> None:
    from pathlib import Path

    package_dir = Path(__file__).parents[1] / "src" / "auralith"
    assert (package_dir / "ui" / "window.py").is_file()

from auralith import __version__
from auralith.main import main


def test_package_has_development_version() -> None:
    assert __version__ == "0.1.0.dev0"


def test_entry_point_is_safe_and_returns_success(capsys) -> None:
    assert main() == 0
    assert "no assistant features are enabled yet" in capsys.readouterr().out

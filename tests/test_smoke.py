import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_default_config_valid():
    config_path = ROOT / "config" / "default.toml"
    assert config_path.exists()
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    assert "game" in data
    assert data["game"]["fps"] == 60
    assert data["web"]["port"] == 9001


def test_core_modules_import():
    import settings
    import sound
    import assets
    import entities
    import level
    import rendering
    import game

    assert hasattr(game, "main")
    assert hasattr(settings, "FPS") or hasattr(settings, "WIDTH") or len(dir(settings)) > 0

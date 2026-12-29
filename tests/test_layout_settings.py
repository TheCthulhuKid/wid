import pytest
from helpers import active_tab, collapsed, run_app

from wid.settings import Settings, load_settings, save_settings

pytestmark = pytest.mark.ui


def test_saved_layout_and_theme_are_restored_on_start_without_rewriting_the_file(tmp_path):
    path = tmp_path / "settings.json"
    saved = Settings(theme="gruvbox", tab="session", strain_collapsed=True, items_collapsed=True)
    save_settings(saved, path)
    before = path.read_text(encoding="utf-8")

    async def scenario(app, pilot):
        assert app.theme == "gruvbox"
        assert active_tab(app) == "tab-session"
        assert collapsed(app, "strain") and collapsed(app, "items")

    run_app(scenario, size=(100, 45), settings_path=path)
    assert path.read_text(encoding="utf-8") == before


def test_layout_changes_are_saved_with_the_other_settings(tmp_path):
    path = tmp_path / "settings.json"
    save_settings(Settings(theme="nord"), path)

    async def scenario(app, pilot):
        app.theme = "dracula"
        await pilot.press("s", "t")
        await pilot.pause()

    run_app(scenario, size=(100, 45), settings_path=path)
    saved = load_settings(path)
    assert (saved.theme, saved.tab, saved.strain_collapsed, saved.items_collapsed) == (
        "dracula",
        "session",
        True,
        None,
    )

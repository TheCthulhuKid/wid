from wid.settings import Settings, load_settings, save_settings


def test_settings_round_trip_and_create_their_folder(tmp_path):
    path = tmp_path / "nested" / "wid" / "settings.json"
    assert load_settings(path) == Settings()
    save_settings(Settings(theme="nord"), path)
    assert load_settings(path) == Settings(theme="nord")


def test_invalid_content_gives_defaults_and_unknown_keys_are_ignored(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("not json", encoding="utf-8")
    assert load_settings(path) == Settings()
    path.write_text('{"theme": "nord", "future": true}', encoding="utf-8")
    assert load_settings(path) == Settings(theme="nord")

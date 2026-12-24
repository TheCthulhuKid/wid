from helpers import PAGE, ScriptedRandom, act, browser

from wid.game import Game
from wid.profiles import Genre


def started(faces=(4,) * 8):
    game = Game(rng=ScriptedRandom(faces))
    game.start_game((1, 2, 3))
    game.roll()
    return game


def test_a_browser_save_opens_in_the_terminal_and_the_reverse(tmp_path):
    path = str(tmp_path / "game.json")
    game = started()
    client = browser(game)
    sheet = act(client, "save", **{"session-name": "Friday", "session-path": path}).text
    assert f"Saved Friday to {path}." in sheet
    terminal = Game()
    terminal.load(*terminal.read_save(path))
    assert terminal.session.model_dump() == game.session.model_dump()

    # A browser with nothing to lose loads a terminal save at once.
    terminal.name = "From the terminal"
    terminal.save(overwrite=True)
    fresh = Game()
    act(browser(fresh), "load", **{"session-path": path})
    assert fresh.name == "From the terminal"


def test_saving_over_a_file_and_loading_over_a_game_ask_first(tmp_path):
    path = str(tmp_path / "game.json")
    game = started()
    client = browser(game)
    fields = {"session-name": "Friday", "session-path": path}
    act(client, "save", **fields)
    asked = act(client, "save", **fields).text
    assert "Replace the existing save at" in asked
    assert 'name="overwrite"' in asked
    assert "Saved Friday" in act(client, "save", overwrite="1", **fields).text

    other = started()
    other_client = browser(other)
    asked = act(other_client, "load", **{"session-path": path}).text
    assert "Load Friday? This replaces the current game and history." in asked
    assert other.name == ""
    act(other_client, "load", confirm="1", **{"session-path": path})
    assert other.name == "Friday"


def test_the_history_exports_to_a_file_and_downloads(tmp_path):
    game = started()
    game.name = "Friday"
    # A non-ASCII letter: the download name must still fit in a header.
    game.path = str(tmp_path / "kämpaign.json")
    client = browser(game)
    target = str(tmp_path / "notes.md")
    assert f"Exported 1 history entries to {target}." in act(client, "export", **{"export-path": target}).text
    asked = act(client, "export", **{"export-path": target}).text
    assert "Replace the existing file at" in asked
    # Replace must write the file the question names.
    assert f'name="export-path" value="{target}"' in asked

    download = client.get("/history.md")
    assert download.status_code == 200
    assert download.headers["content-disposition"] == 'attachment; filename="k_mpaign.md"'
    assert download.text == game.history_text()
    assert download.text.startswith("# Friday")


def test_the_first_page_offers_back_a_game_left_unsaved(tmp_path):
    recovery = tmp_path / "recovery.json"
    left = Game(rng=ScriptedRandom([4] * 8), recovery_path=recovery)
    left.start_game((1, 2, 3))
    left.roll()
    left.keep_recovery()

    game = Game(recovery_path=recovery)
    client = browser(game)
    assert "Restore that game?" in client.get("/").text
    act(client, "restore", confirm="1")
    assert game.session.model_dump() == left.session.model_dump()
    typed = client.post("/typed", data={"sheet": "1", "notes": "Keep the map."}, headers=PAGE)
    assert (typed.status_code, typed.text) == (200, "")
    assert "Keep the map." in recovery.read_text(encoding="utf-8")


def test_a_game_left_unsaved_is_offered_back_once_not_on_every_visit(tmp_path):
    recovery = tmp_path / "recovery.json"
    left = started()
    left.write_recovery(recovery)

    client = browser(Game(recovery_path=recovery))
    assert "data-ask" in client.get("/").text
    assert "data-ask" not in client.get("/").text


def test_a_save_downloads_and_uploads_into_another_game():
    game = started()
    game.name = "Friday"
    download = browser(game).get("/session.json")
    assert download.headers["content-disposition"] == 'attachment; filename="Friday.json"'

    fresh = Game()
    assert act(browser(fresh), "upload", **{"session-file": download.text}).status_code == 200
    assert fresh.session.model_dump() == game.session.model_dump()
    assert (fresh.name, fresh.path) == ("Friday", "")

    other = started()
    other_client = browser(other)
    asked = act(other_client, "upload", **{"session-file": download.text}).text
    assert "Load Friday? This replaces the current game and history." in asked
    act(other_client, "upload", confirm="1", **{"session-file": download.text})
    assert other.name == "Friday"
    other.name = "x" * 101
    assert other_client.get("/session.json").text == "String should have at most 100 characters"


def test_typed_text_reaches_the_recovery_copy_when_a_choice_is_refused(tmp_path):
    recovery = tmp_path / "recovery.json"
    game = started()
    game.recovery_path = recovery
    typed = {"sheet": "1", "notes": "Keep the map.", "fear": "7"}
    browser(game).post("/typed", data=typed, headers=PAGE)
    assert "Keep the map." in recovery.read_text(encoding="utf-8")


def test_save_first_over_an_existing_file_asks_and_keeps_the_kit_change(tmp_path):
    game = started()
    client = browser(game)
    fields = {"session-name": "Friday", "session-path": str(tmp_path / "game.json")}
    act(client, "save", **fields)
    asked = act(client, "change-kit", **{"save-first": "oldheart"}, **fields)
    assert 'name="save-first" value="oldheart"' in asked.text
    assert game.session.profile_id == Genre.CORE
    act(client, "change-kit", overwrite="1", **{"save-first": "oldheart"}, **fields)
    assert game.session.profile_id == Genre.OLDHEART

from helpers import ScriptedRandom, act, browser, started

from wid.game import Game


def rolled():
    """A started game with one roll, so there is something to lose."""
    game = started()
    game.roll()
    return game


def test_saving_over_a_file_and_loading_over_a_game_ask_first(tmp_path):
    path = str(tmp_path / "game.json")
    game = rolled()
    client = browser(game)
    fields = {"session-name": "Friday", "session-path": path}
    act(client, "save", **fields)
    assert 'name="overwrite"' in act(client, "save", **fields).text
    assert act(client, "save", overwrite="1", **fields).status_code == 200

    other = rolled()
    other_client = browser(other)
    act(other_client, "load", **{"session-path": path})
    assert other.name == ""
    act(other_client, "load", confirm="1", **{"session-path": path})
    assert other.name == "Friday"


def test_the_first_page_offers_back_a_game_left_unsaved_once(tmp_path):
    recovery = tmp_path / "recovery.json"
    left = Game(rng=ScriptedRandom([4] * 8), recovery_path=recovery)
    left.start_game((1, 2, 3))
    left.roll()
    left.keep_recovery()

    game = Game(recovery_path=recovery)
    client = browser(game)
    assert "data-ask" in client.get("/").text
    assert "data-ask" not in client.get("/").text
    act(client, "restore", confirm="1")
    assert game.session.model_dump() == left.session.model_dump()


def test_a_save_downloads_and_uploads_into_another_game():
    game = rolled()
    game.name = "Friday"
    download = browser(game).get("/session.json")
    assert download.headers["content-disposition"] == 'attachment; filename="Friday.json"'

    fresh = Game()
    assert act(browser(fresh), "upload", **{"session-file": download.text}).status_code == 200
    assert fresh.session.model_dump() == game.session.model_dump()
    assert (fresh.name, fresh.path) == ("Friday", "")

    other = rolled()
    other_client = browser(other)
    act(other_client, "upload", **{"session-file": download.text})
    assert other.name == ""
    act(other_client, "upload", confirm="1", **{"session-file": download.text})
    assert other.name == "Friday"

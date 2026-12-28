from fastapi.testclient import TestClient
from helpers import act, browser

from wid.game import Game
from wid.gm import GmGame
from wid.web.app import create_app


def both_roles():
    """A browser signed in to a wid that holds a player's game and a GM's."""
    player, gm = Game(), GmGame()
    client = TestClient(create_app(player, "token", other=gm), base_url="http://127.0.0.1")
    client.get("/?token=token")
    return client, player, gm


def test_the_player_and_gm_pages_keep_separate_games():
    client, player, gm = both_roles()

    act(client, "roll-d6", role="gm")

    assert (len(player.history), len(gm.history)) == (0, 1)
    assert 'name="role" value="gm"' in client.get("/gm").text


def test_each_page_links_to_the_other_when_both_games_are_held():
    client, _, _ = both_roles()

    assert 'href="/gm"' in client.get("/").text
    assert 'href="/"' in client.get("/gm").text
    assert 'href="/gm"' in act(client, "update", role="player").text
    assert 'href="/gm"' not in browser(Game()).get("/").text

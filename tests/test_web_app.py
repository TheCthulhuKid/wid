from fastapi.testclient import TestClient
from helpers import PAGE, ScriptedRandom, browser

from wid.game import Game
from wid.web.app import create_app

TOKEN = "launch-token"


def client(game=None, host="127.0.0.1"):
    """A browser that has not opened the address with the token yet, as ``helpers.browser`` has."""
    app = create_app(game or Game(rng=ScriptedRandom([4] * 8)), TOKEN)
    return TestClient(app, base_url=f"http://{host}")


def test_actions_take_the_sheet_fields_change_the_game_and_return_the_sheet():
    game = Game(rng=ScriptedRandom([4] * 4))
    page = browser(game)
    page.post("/actions/start-game", data={"rank": ["1", "2", "3"]}, headers=PAGE)
    sheet = {"sheet": "1", "fear": "0", "name-appropriate_item": "Sword <b>"}
    response = page.post("/actions/roll", data=sheet, headers=PAGE)
    assert response.status_code == 200
    assert game.session.bonuses.appropriate_item == "Sword <b>"
    assert "Roll: Core WiD, Athleticism (rank 1)" in response.text
    assert "<b>" not in response.text


def test_the_address_works_once_and_the_cookie_after():
    first = client()
    first.get(f"/?token={TOKEN}")
    second = TestClient(first.app, base_url="http://127.0.0.1")
    refused = second.get(f"/?token={TOKEN}")
    assert refused.status_code == 403 and "Start wid again" in refused.text
    assert first.get(f"/?token={TOKEN}").status_code == 200


def test_a_second_wid_in_the_same_browser_keeps_the_first_signed_in():
    first = client()
    opened = first.get(f"/?token={TOKEN}", follow_redirects=False)
    assert "samesite=strict" in opened.headers["set-cookie"].lower()
    second = TestClient(create_app(Game(), "other"), base_url="http://127.0.0.1")
    second.cookies = first.cookies
    second.get("/?token=other")
    first.cookies = second.cookies
    assert first.get("/").status_code == 200


def test_actions_need_the_page_header_and_a_local_host():
    page = browser(Game())
    assert page.post("/actions/roll").status_code == 403
    assert client(host="wid.example").get(f"/?token={TOKEN}").status_code == 400


def test_every_reply_carries_the_security_and_cache_headers():
    refused = client().get("/")
    script = browser(Game()).get("/static/sheet.js")
    for reply in (refused, script):
        assert "default-src 'self'" in reply.headers["content-security-policy"]
    assert script.headers["cache-control"] == "no-cache"

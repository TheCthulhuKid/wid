import asyncio

from fastapi.testclient import TestClient
from helpers import PAGE, ScriptedRandom, browser

from wid.game import Game
from wid.web.app import create_app, download, token_cookie

TOKEN = "launch-token"


def client(game=None, host="127.0.0.1"):
    """A browser that has not opened the address with the token yet, as ``helpers.browser`` has."""
    app = create_app(game or Game(rng=ScriptedRandom([4] * 8)), TOKEN)
    return TestClient(app, base_url=f"http://{host}")


def test_actions_take_the_sheet_fields_change_the_game_and_return_the_sheet():
    game = Game(rng=ScriptedRandom([4] * 4))
    page = browser(game)
    refused = page.post("/actions/roll", headers=PAGE)
    assert "press Start game first" in refused.text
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


def test_the_token_is_swapped_for_a_cookie_and_then_required():
    browser = client()
    assert browser.get("/").status_code == 403
    opened = browser.get(f"/?token={TOKEN}", follow_redirects=False)
    assert (opened.status_code, opened.headers["location"]) == (303, "/")
    assert "samesite=strict" in opened.headers["set-cookie"].lower()
    assert browser.cookies[token_cookie(TOKEN)] != TOKEN
    assert browser.get("/").status_code == 200
    # A second wid in the same browser does not lock the first one out.
    second = TestClient(create_app(Game(), "other"), base_url="http://127.0.0.1")
    second.cookies = browser.cookies
    second.get("/?token=other")
    browser.cookies = second.cookies
    assert browser.get("/").status_code == 200


def test_actions_need_the_page_header_and_a_local_host():
    page = browser(Game())
    assert page.post("/actions/roll").status_code == 403
    assert client(host="wid.example").get(f"/?token={TOKEN}").status_code == 400


def test_every_reply_allows_only_the_pages_own_scripts():
    refused = client().get("/")
    page = browser(Game()).get("/")
    for reply in (refused, page):
        assert "default-src 'self'" in reply.headers["content-security-policy"]
    assert "<script>" not in page.text


def test_the_browser_checks_for_a_newer_script():
    script = browser(Game()).get("/static/sheet.js")
    assert script.headers["cache-control"] == "no-cache"


def test_a_refused_download_answers_404_and_asks_for_no_name():
    def refuse() -> str:
        raise ValueError("Nothing to download.")

    def name() -> str:
        raise AssertionError("the name was asked for")

    reply = asyncio.run(download(asyncio.Lock(), refuse, name, "text/plain"))

    assert reply.status_code == 404

"""A built-in check that an installation works, for release builds and bug reports.

It runs the real application headless (no terminal needed), so the same check works from
source, from an installed package and from a frozen program on any system.
"""

import asyncio
import re
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from random import Random
from typing import Any, NamedTuple

import uvicorn
from textual.pilot import Pilot
from textual.widgets import Markdown, TabbedContent, TextArea

from wid.base_game import BaseGame
from wid.game import Game
from wid.gm import GmGame
from wid.settings import load_settings
from wid.ui.app import RollerApp
from wid.ui.base import BaseApp
from wid.ui.gm_app import GmApp
from wid.web.app import PAGES, create_app, token_cookie
from wid.web.server import HOST, listening_socket

type Check[A] = Callable[[A, Pilot, Path], Awaitable[None]]


def require(condition: object, message: str) -> None:
    if not condition:
        raise AssertionError(message)


async def check_screen(app: RollerApp, pilot: Pilot, folder: Path) -> None:
    require(app.query_one("#genre"), "the genre selector is missing")
    width = app.query_one("#output").styles.width
    require(width is not None and width.is_fraction, "the stylesheet did not load")


async def check_roll(app: RollerApp, pilot: Pilot, folder: Path) -> None:
    await pilot.click("#start-game")
    await pilot.pause()
    require(app.session.attributes is not None, "Start game did not set the attributes")
    await pilot.press("ctrl+r")
    result = app.session.current_result
    require(result is not None and len(result.dice) == 4, "the roll produced no result")
    require(len(app.history) == 1, "the roll was not recorded in the history")


async def check_shortcuts(app: RollerApp, pilot: Pilot, folder: Path) -> None:
    tabs = app.query_one("#details", TabbedContent)
    await pilot.press("s")
    require(tabs.active == "tab-session", "the S shortcut did not open the Session tab")
    await pilot.press("c")
    require(tabs.active == "tab-character", "the C shortcut did not open the Character tab")


async def check_theme(app: RollerApp, pilot: Pilot, folder: Path) -> None:
    app.theme = "nord"
    await pilot.pause()
    require(load_settings(folder / "settings.json").theme == "nord", "the theme was not saved")


async def check_notes_preview(app: RollerApp, pilot: Pilot, folder: Path) -> None:
    app.query_one("#session-notes", TextArea).load_text("# Heading\n\n- item")
    app.query_one("#details", TabbedContent).active = "tab-session"
    await pilot.pause()
    await pilot.click("#toggle-notes-preview")
    await pilot.pause()
    require(app.query_one("#notes-preview", Markdown).query("MarkdownH1"), "no Markdown preview")


async def check_export(app: RollerApp, pilot: Pilot, folder: Path) -> None:
    target = folder / "history.md"
    app.export_history_path(str(target))
    await pilot.pause()
    require(target.is_file(), "the history was not exported")
    require("## 1." in target.read_text(encoding="utf-8"), "the exported history is empty")


async def http_get(port: int, target: str, cookie: str = "") -> str:
    """One plain HTTP request, so the check needs no HTTP client library."""
    reader, writer = await asyncio.open_connection(HOST, port)
    request = f"GET {target} HTTP/1.1\r\nHost: {HOST}\r\nConnection: close\r\n"
    if cookie:
        request += f"Cookie: {cookie}\r\n"
    writer.write(f"{request}\r\n".encode())
    await writer.drain()
    response = await asyncio.wait_for(reader.read(), timeout=10)
    writer.close()
    await writer.wait_closed()
    return response.decode("utf-8", "replace")


def set_cookie(response: str, name: str) -> str:
    """The ``name=value`` pair a raw HTTP response sets for cookie ``name``."""
    match = re.search(rf"^set-cookie: ({re.escape(name)}=[^;\r\n]*)", response, re.I | re.M)
    if match is None:
        raise AssertionError("the address with the token set no cookie")
    return match.group(1)


async def served_page(game: BaseGame) -> str:
    """Serve ``game`` for real, as ``wid`` does, and return its page.

    In a frozen release this proves uvicorn's by-name imports and the page's templates and
    static files were bundled.
    """
    token = "self-test"
    sock = listening_socket(0)
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(game, token), log_level="warning"))
    serving = asyncio.create_task(server.serve(sockets=[sock]))
    try:
        for _ in range(200):
            if server.started or serving.done():
                break
            await asyncio.sleep(0.025)
        # A server that crashed while starting (say, a module missing from a frozen build)
        # reports its own error here; the socket would otherwise accept and never answer.
        if serving.done():
            serving.result()
        require(server.started, "the web server did not start")
        address = PAGES[game.role]
        opened = await http_get(port, f"{address}?token={token}")
        require(opened.startswith("HTTP/1.1 303"), "the address with the token was not accepted")
        cookie = set_cookie(opened, token_cookie(token))
        page = await http_get(port, address, cookie)
        require(page.startswith("HTTP/1.1 200"), "the page was not served")
        style = await http_get(port, "/static/sheet.css", cookie)
        require(style.startswith("HTTP/1.1 200"), "the page's stylesheet was not served")
    finally:
        server.should_exit = True
        await serving
        sock.close()
    return page


async def check_browser(app: BaseApp, pilot: Pilot, folder: Path) -> None:
    require("Roll" in await served_page(Game()), "the character sheet was not served")


async def check_gm_activation(app: GmApp, pilot: Pilot, folder: Path) -> None:
    await pilot.click("#add-danger")
    await pilot.pause()
    require(len(app.game.scene.dangers) == 1, "Add Danger did not add a Danger")
    await pilot.press("ctrl+r")
    require(app.game.last_activation is not None, "the activation produced no roll")
    require(len(app.history) == 2, "the activation was not recorded in the history")


async def check_gm_page(app: BaseApp, pilot: Pilot, folder: Path) -> None:
    require("Activate Danger" in await served_page(GmGame()), "the GM page was not served")


# The checks of the player's screen, then the GM's, each run in one headless app.
CHECKS: tuple[tuple[str, Check[RollerApp]], ...] = (
    ("start screen and stylesheet", check_screen),
    ("start a game and roll", check_roll),
    ("keyboard shortcuts", check_shortcuts),
    ("theme saved to the settings file", check_theme),
    ("Markdown notes preview", check_notes_preview),
    ("history export", check_export),
    ("browser version served", check_browser),
)
GM_CHECKS: tuple[tuple[str, Check[GmApp]], ...] = (
    ("GM screen activates a Danger", check_gm_activation),
    ("GM page served", check_gm_page),
)
SUITES: tuple[tuple[type[BaseApp[Any]], tuple[tuple[str, Check[Any]], ...]], ...] = (
    (RollerApp, CHECKS),
    (GmApp, GM_CHECKS),
)


class Checked(NamedTuple):
    name: str
    # None when the check passed.
    error: str | None = None


async def run_checks(folder: Path) -> list[Checked]:
    """Run every suite's checks in one headless app each."""
    results: list[Checked] = []
    for app_class, checks in SUITES:
        app = app_class(rng=Random(1), settings_path=folder / "settings.json")
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            for name, check in checks:
                try:
                    await check(app, pilot, folder)
                except Exception as error:
                    results.append(Checked(name, f"{type(error).__name__}: {error}"))
                else:
                    results.append(Checked(name))
    return results


def run_self_test() -> int:
    """Print one line per check and return the process exit code (0 = all passed)."""
    with tempfile.TemporaryDirectory(prefix="wid-selftest-") as folder:
        results = asyncio.run(run_checks(Path(folder)))
    for name, error in results:
        print(f"{'ok  ' if error is None else 'FAIL'} {name}" + (f" - {error}" if error else ""))
    failed = [name for name, error in results if error is not None]
    print("wid self-test passed" if not failed else f"wid self-test FAILED ({len(failed)})")
    return 1 if failed else 0

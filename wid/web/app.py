"""The FastAPI application the browser talks to: one game, reachable only from this machine.

Three checks guard every request, because save and export can write files:

- the Host header must be ``127.0.0.1`` or ``localhost``, against DNS rebinding;
- the per-launch token in the URL ``wid --web`` opens. Other users of the computer can read
  it on the browser's command line, so it works once. It is swapped for a ``SameSite=Strict``
  cookie holding a second secret, so another site cannot borrow the player's session. The
  cookie is named after the token, because browsers share cookies across ports: with one name,
  a second ``wid --web`` would replace the first one's cookie and lock its page out;
- actions must carry the ``HX-Request`` header that ``sheet.js`` adds. Browsers only let another
  origin add a custom header after a CORS check, which this app never grants. That matters
  because SameSite treats every ``localhost`` port as the same site, so the cookie alone would
  not stop a page served by some other local program.
"""

import asyncio
import hashlib
import re
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.templating import Jinja2Templates

from wid.base_game import BaseGame, player_message
from wid.game import Game
from wid.gm import GmGame
from wid.web.forms import (
    ACTIONS,
    GM_ACTIONS,
    NeedsConfirmation,
    SheetForm,
    collect,
    collect_gm,
    recovery_question,
)
from wid.web.view import COLOURS, KIT_RULES, css_variables, gm_context, sheet_context

HOSTS = ["127.0.0.1", "localhost"]
HERE = Path(__file__).parent
# The page's colours as CSS variables, worked out once (only page.html uses them).
COLOUR_VARIABLES = {scheme: css_variables(scheme) for scheme in COLOURS} | {"kit_rules": KIT_RULES}
TEMPLATES = Jinja2Templates(directory=HERE / "templates")


class Mode[G](NamedTuple):
    """A page: its template, its action table, and how it reads and shows its game."""

    template: str
    actions: dict[str, Callable[[G, SheetForm], str]]
    collect: Callable[[G, SheetForm], None]
    context: Callable[..., dict[str, object]]


MODES: dict[type[BaseGame[Any, Any]], Mode[Any]] = {
    Game: Mode("sheet.html", ACTIONS, collect, sheet_context),
    GmGame: Mode("gm.html", GM_ACTIONS, collect_gm, gm_context),
}


def token_cookie(token: str) -> str:
    """The cookie that holds this launch's token; a hash of it, so the name gives nothing away."""
    return f"wid_token_{hashlib.sha256(token.encode()).hexdigest()[:16]}"


# The page loads only its own files. Inline styles stay allowed for the colour variables in
# page.html. Scripts, the risky part, come only from /static.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)
# no-cache makes the browser check each file is current, so a newer wid never runs with an old
# sheet.js. Without it, browsers guess how long to keep a file.
REPLY_HEADERS = {"Content-Security-Policy": CONTENT_SECURITY_POLICY, "Cache-Control": "no-cache"}
OPEN_FROM_ADDRESS = "Open wid from the address it printed when it started."
ADDRESS_USED = (
    "That address works once, and a browser has opened it already. "
    "Start wid again to play in another browser."
)


def matches(offered: str, token: str) -> bool:
    # Compared as bytes: compare_digest refuses non-ASCII text, which a forged cookie could hold.
    return secrets.compare_digest(offered.encode(), token.encode())


def attachment(text: str, media_type: str, name: str) -> Response:
    """A download of ``text`` saved as ``name``."""
    # The name goes into a response header, which only carries ASCII, so anything else
    # (a quote, a line break, a letter like 日) becomes "_".
    filename = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(text, media_type=media_type, headers=headers)


def render(
    request: Request,
    template: str,
    mode: Mode,
    game: BaseGame,
    message: str,
    *,
    preview: bool = False,
    ask: NeedsConfirmation | None = None,
    export_path: str = "",
) -> Response:
    context = mode.context(game, message, preview=preview, ask=ask, export_path=export_path)
    return TEMPLATES.TemplateResponse(request, template, context | COLOUR_VARIABLES)


def create_app(game: BaseGame, token: str, *, greeting: str = "") -> FastAPI:
    """The app for ``game``, a player's or a GM's; ``greeting`` is shown once, on the first page
    (a file opened, say)."""
    mode = MODES[type(game)]
    # No interactive API docs: this app serves one local player, not API clients.
    app = FastAPI(title="wid", docs_url=None, redoc_url=None, openapi_url=None)
    # No handler awaits while holding it yet, so today it changes nothing. It keeps each action
    # whole if one ever does.
    lock = asyncio.Lock()
    cookie = token_cookie(token)
    session = secrets.token_urlsafe(16)
    opened = False

    def refused() -> Response:
        return PlainTextResponse(ADDRESS_USED if opened else OPEN_FROM_ADDRESS, 403)

    def open_address(offered: str, signed_in: bool) -> Response:
        """Swap the address's token for the cookie, the first time only."""
        nonlocal opened
        if signed_in:
            return RedirectResponse("/", status_code=303)
        if opened or not matches(offered, token):
            return refused()
        opened = True
        response = RedirectResponse("/", status_code=303)
        response.set_cookie(cookie, session, httponly=True, samesite="strict")
        return response

    @app.middleware("http")
    async def require_token(request: Request, call_next: RequestResponseEndpoint) -> Response:
        signed_in = matches(request.cookies.get(cookie, ""), session)
        if (offered := request.query_params.get("token")) is not None:
            return open_address(offered, signed_in)
        if not signed_in:
            return refused()
        if request.method != "GET" and request.headers.get("HX-Request") != "true":
            return PlainTextResponse("Actions only come from the wid page.", 403)
        return await call_next(request)

    @app.middleware("http")
    async def reply_headers(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.update(REPLY_HEADERS)
        return response

    # Added last so it runs first: a foreign Host never reaches the token check.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def page(request: Request) -> Response:
        nonlocal greeting
        async with lock:
            message, greeting = greeting, ""
            return render(request, "page.html", mode, game, message, ask=recovery_question(game))

    @app.post("/typed", response_class=PlainTextResponse)
    async def typed(request: Request) -> str:
        """Keep typed text without redrawing the page, which would move the cursor."""
        body = await request.body()
        async with lock:
            try:
                mode.collect(game, SheetForm(body))
            except ValueError as error:
                return player_message(error)
            return game.keep_recovery()

    @app.post("/actions/{name}", response_class=HTMLResponse)
    async def act(name: str, request: Request) -> Response:
        action = mode.actions.get(name)
        if action is None:
            raise HTTPException(404, "No such action")
        body = await request.body()
        async with lock:
            preview, ask, export_path = False, None, ""
            try:
                form = SheetForm(body)
                preview = form.ticked("notes-preview")
                export_path = form.text("export-path")
                mode.collect(game, form)
                message = action(game, form)
            except NeedsConfirmation as question:
                message, ask = "", question
            except ValueError as error:
                message = player_message(error)
            if warning := game.keep_recovery():
                message = f"{message} {warning}".strip()
            return render(
                request,
                mode.template,
                mode,
                game,
                message,
                preview=preview,
                ask=ask,
                export_path=export_path,
            )

    @app.get("/history.md")
    async def download_history() -> Response:
        async with lock:
            try:
                text = game.history_text()
            except ValueError as error:
                return PlainTextResponse(player_message(error), 404)
            name = Path(game.default_export_path()).name
        return attachment(text, "text/markdown; charset=utf-8", name)

    @app.get("/session.json")
    async def download_save() -> Response:
        async with lock:
            try:
                text = game.save_text()
            except ValueError as error:
                return PlainTextResponse(player_message(error), 404)
            name = game.save_file_name()
        return attachment(text, "application/json", name)

    if isinstance(game, GmGame):

        @app.get("/scenario.md")
        async def download_scenario() -> Response:
            async with lock:
                try:
                    text = game.scenario_text()
                except ValueError as error:
                    return PlainTextResponse(player_message(error), 404)
                name = game.scenario_file_name()
            return attachment(text, "text/markdown; charset=utf-8", name)

    return app

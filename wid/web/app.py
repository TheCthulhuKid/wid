"""The FastAPI application the browser talks to. It holds the player's game and the GM's, and is
reachable only from this machine.

Three checks guard every request, because save and export can write files:

- the Host header must be ``127.0.0.1`` or ``localhost``, against DNS rebinding;
- the per-launch token in the URL ``wid`` opens. Other users of the computer can read
  it on the browser's command line, so it works once. It is swapped for a ``SameSite=Strict``
  cookie holding a second secret, so another site cannot borrow the player's session. The
  cookie is named after the token, because browsers share cookies across ports: with one name,
  a second ``wid`` would replace the first one's cookie and lock its page out;
- actions must carry the ``HX-Request`` header that ``sheet.js`` adds. Browsers only let another
  origin add a custom header after a CORS check, which this app never grants. That matters
  because SameSite treats every ``localhost`` port as the same site, so the cookie alone would
  not stop a page served by some other local program.
"""

import asyncio
import hashlib
import re
import secrets
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, NamedTuple

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import URL
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.templating import Jinja2Templates

from wid.base_game import BaseGame, player_message
from wid.game import Game
from wid.gm import GmGame
from wid.sessions import Role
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
PAGES: dict[Role, str] = {Role.PLAYER: "/", Role.GM: "/gm"}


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
    other_page: str = "",
) -> Response:
    context = mode.context(game, message, preview=preview, ask=ask, export_path=export_path)
    return TEMPLATES.TemplateResponse(
        request, template, context | COLOUR_VARIABLES | {"other_page": other_page}
    )


def create_app(
    game: BaseGame, token: str, *, greeting: str = "", other: BaseGame[Any, Any] | None = None
) -> FastAPI:
    """The app for ``game``, a player's or a GM's, and for ``other``, the other role's game, when
    given. Each game has its own page (see ``PAGES``), and a request names its game in ``role``.

    ``greeting`` is shown once, on the first page opened (a file opened, say).
    """
    # No interactive API docs: this app serves one local player, not API clients.
    app = FastAPI(title="wid", docs_url=None, redoc_url=None, openapi_url=None)
    lock = asyncio.Lock()
    cookie = token_cookie(token)
    session = secrets.token_urlsafe(16)
    opened = False
    games = {game.role: game}
    if other is not None:
        games[other.role] = other

    def chosen(role: str | None) -> tuple[BaseGame[Any, Any], Mode[Any]]:
        if not role and len(games) == 1:
            picked = game
        else:
            try:
                picked = games[Role(role or "")]
            except (ValueError, KeyError):
                raise HTTPException(400, "Unknown role.") from None
        return picked, MODES[type(picked)]

    def other_page(shown: BaseGame[Any, Any]) -> str:
        if shown.role.other not in games:
            return ""
        return PAGES[shown.role.other]

    def refused() -> Response:
        return PlainTextResponse(ADDRESS_USED if opened else OPEN_FROM_ADDRESS, 403)

    def open_address(offered: str, signed_in: bool, path: str) -> Response:
        """Swap the address's token for the cookie, the first time only."""
        nonlocal opened
        if signed_in:
            return RedirectResponse(path, status_code=303)
        if opened or not matches(offered, token):
            return refused()
        opened = True
        response = RedirectResponse(path, status_code=303)
        response.set_cookie(cookie, session, httponly=True, samesite="strict")
        return response

    @app.middleware("http")
    async def require_token(request: Request, call_next: RequestResponseEndpoint) -> Response:
        signed_in = matches(request.cookies.get(cookie, ""), session)
        if (offered := request.query_params.get("token")) is not None:
            rest = request.url.remove_query_params("token")
            return open_address(offered, signed_in, str(URL(path=rest.path, query=rest.query)))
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

    @app.exception_handler(StarletteHTTPException)
    async def refusal(_request: Request, error: StarletteHTTPException) -> Response:
        """A refusal as plain text, which the page puts in its feedback line as it comes."""
        return PlainTextResponse(str(error.detail), error.status_code)

    # Added last so it runs first: a foreign Host never reaches the token check.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    def page_for(shown: BaseGame[Any, Any]) -> Callable[[Request], Awaitable[Response]]:
        mode = MODES[type(shown)]
        asked = False

        async def page(request: Request) -> Response:
            nonlocal greeting
            nonlocal asked
            async with lock:
                message, greeting = greeting, ""
                ask = recovery_question(shown) if not asked else None
                asked = True
                return render(
                    request,
                    "page.html",
                    mode,
                    shown,
                    message,
                    ask=ask,
                    other_page=other_page(shown),
                )

        return page

    for role, shown in games.items():
        app.add_api_route(PAGES[role], page_for(shown), response_class=HTMLResponse)

    @app.post("/typed", response_class=PlainTextResponse)
    async def typed(request: Request) -> str:
        """Keep typed text without redrawing the page, which would move the cursor."""
        body = await request.body()
        form = SheetForm(body)
        shown, mode = chosen(form.get("role"))
        async with lock:
            message = ""
            try:
                mode.collect(shown, form)
            except ValueError as error:
                message = player_message(error)
            return f"{message} {shown.keep_recovery()}".strip()

    @app.post("/actions/{name}", response_class=HTMLResponse)
    async def act(name: str, request: Request) -> Response:
        body = await request.body()
        form = SheetForm(body)
        shown, mode = chosen(form.get("role"))
        action = mode.actions.get(name)
        if action is None:
            raise HTTPException(404, "No such action")
        async with lock:
            preview, ask, export_path = False, None, ""
            try:
                preview = form.ticked("notes-preview")
                export_path = form.text("export-path")
                mode.collect(shown, form)
                message = action(shown, form)
            except NeedsConfirmation as question:
                message, ask = "", question
            except ValueError as error:
                message = player_message(error)
            if warning := shown.keep_recovery():
                message = f"{message} {warning}".strip()
            return render(
                request,
                mode.template,
                mode,
                shown,
                message,
                preview=preview,
                ask=ask,
                export_path=export_path,
                other_page=other_page(shown),
            )

    @app.get("/history.md")
    async def download_history(role: str | None = None) -> Response:
        shown, _ = chosen(role)
        async with lock:
            try:
                text = shown.history_text()
            except ValueError as error:
                return PlainTextResponse(player_message(error), 404)
            name = Path(shown.default_export_path()).name
        return attachment(text, "text/markdown; charset=utf-8", name)

    @app.get("/session.json")
    async def download_save(role: str | None = None) -> Response:
        shown, _ = chosen(role)
        async with lock:
            try:
                text = shown.save_text()
            except ValueError as error:
                return PlainTextResponse(player_message(error), 404)
            name = shown.save_file_name()
        return attachment(text, "application/json", name)

    gm = games.get(Role.GM)
    if isinstance(gm, GmGame):

        @app.get("/scenario.md")
        async def download_scenario() -> Response:
            async with lock:
                try:
                    text = gm.scenario_text()
                except ValueError as error:
                    return PlainTextResponse(player_message(error), 404)
                name = gm.scenario_file_name()
            return attachment(text, "text/markdown; charset=utf-8", name)

    return app

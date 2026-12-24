from collections.abc import Callable
from pathlib import Path
from typing import Any

from wid.base_game import BaseGame
from wid.sessions import Role
from wid.settings import gm_recovery_path, recovery_path
from wid.ui.base import SWITCH, BaseApp


def make_app(
    role: Role, *, open_path: str | None = None, game: BaseGame[Any, Any] | None = None
) -> BaseApp[Any]:
    """The terminal app for ``role``. Given a ``game`` it carries on with it; without one it
    starts fresh, with that role's recovery copy and the file at ``open_path``."""

    # Imported here to avoid messing with test patches. Even when switching to py3.15 these stay!
    from wid.ui.app import RollerApp  # noqa: PLC0415 (test patches need the import here)
    from wid.ui.gm_app import GmApp  # noqa: PLC0415 (test patches need the import here)

    apps: dict[Role, tuple[type[BaseApp[Any]], Callable[[], Path | None]]] = {
        Role.PLAYER: (RollerApp, recovery_path),
        Role.GM: (GmApp, gm_recovery_path),
    }
    app_class, recovery = apps[role]

    if game is not None:
        return app_class(game=game)
    return app_class(recovery_path=recovery(), open_path=open_path)


def run_roles(role: Role, open_path: str | None = None, make: Callable[..., BaseApp[Any]] = make_app) -> None:
    """Run the terminal apps one after the other, starting with ``role``, until one quits.

    An app that exits with ``SWITCH`` hands over to the other role, which carries on with the
    game it had before. Only the first app opens ``open_path``."""
    games: dict[Role, BaseGame[Any, Any]] = {}
    while True:
        app = make(role, open_path=open_path, game=games.get(role))
        app.other_game = games.get(role.other)
        result = app.run()
        games[role] = app.game
        if result != SWITCH:
            return
        role = role.other
        open_path = None

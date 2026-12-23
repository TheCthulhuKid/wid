from types import SimpleNamespace

from wid.sessions import Role
from wid.ui.base import SWITCH
from wid.ui.switch import run_roles


def test_switching_there_and_back_keeps_both_games():
    results = iter([SWITCH, SWITCH, None])
    started = []

    def make(role, *, open_path=None, game=None):
        app = SimpleNamespace(game=game or object(), run=lambda: next(results))
        started.append((role, open_path, app.game))
        return app

    run_roles(Role.PLAYER, "game.json", make)

    assert [role for role, _, _ in started] == [Role.PLAYER, Role.GM, Role.PLAYER]
    assert [path for _, path, _ in started] == ["game.json", None, None]
    assert started[2][2] is started[0][2]

from types import SimpleNamespace

from wid.ui.base import SWITCH
from wid.ui.switch import Side, run_sides


def test_switching_there_and_back_keeps_both_games():
    results = iter([SWITCH, SWITCH, None])
    started = []

    def make(side, *, open_path=None, game=None):
        app = SimpleNamespace(game=game or object(), run=lambda: next(results))
        started.append((side, open_path, app.game))
        return app

    run_sides(Side.PLAYER, "game.json", make)

    assert [side for side, _, _ in started] == [Side.PLAYER, Side.GM, Side.PLAYER]
    assert [path for _, path, _ in started] == ["game.json", None, None]
    assert started[2][2] is started[0][2]

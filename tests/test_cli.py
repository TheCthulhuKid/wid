from importlib.metadata import distribution
from unittest.mock import call, patch

import pytest

from wid.cli import main
from wid.gm import GmGame
from wid.settings import gm_recovery_path, recovery_path
from wid.web import server


def test_main_launches_roller_app():
    with patch("wid.ui.app.RollerApp") as app:
        main(["--no-web", "game.json"])

    app.assert_called_once_with(recovery_path=recovery_path(), open_path="game.json")
    app.return_value.run.assert_called_once_with()


def test_gm_flag_and_a_gm_file_launch_the_gm_app(tmp_path):
    gm_file = tmp_path / "gm.json"
    GmGame().saved_session("GM").save(gm_file)
    with patch("wid.ui.gm_app.GmApp") as app, patch("wid.ui.app.RollerApp") as roller:
        main(["--no-web", "--gm"])
        main(["--no-web", str(gm_file)])

    assert app.call_args_list == [
        call(recovery_path=gm_recovery_path(), open_path=None),
        call(recovery_path=gm_recovery_path(), open_path=str(gm_file)),
    ]
    roller.assert_not_called()


def test_wid_opens_the_browser_by_default():
    with (
        patch("wid.ui.app.RollerApp") as app,
        patch.object(server, "serve", return_value=0) as serve,
        pytest.raises(SystemExit) as stop,
    ):
        main([])

    assert stop.value.code == 0
    serve.assert_called_once_with(port=None, open_browser=True, open_path=None, gm=False)
    app.assert_not_called()


def test_installed_command_entry_point():
    entry_point = next(point for point in distribution("wid").entry_points if point.name == "wid")

    assert entry_point.group == "console_scripts"
    assert entry_point.load() is main

import asyncio

import pytest
from helpers import ScriptedRandom, click, text
from textual.widgets import (
    Button,
    DataTable,
    Input,
    Select,
    TabbedContent,
    TextArea,
)

from wid.dangers import Ability, DangerClass, Difficulty
from wid.gm import GmGame
from wid.profiles import Genre
from wid.ui.gm_app import GmApp

pytestmark = pytest.mark.ui


def test_a_file_opened_at_start_is_loaded(tmp_path):
    game = GmGame()
    game.add_scenario_danger("Hag", DangerClass.BRUTE, Difficulty.HEAVY)
    game.name = "Friday"
    game.path = str(tmp_path / "gm.json")
    game.save()

    async def scenario():
        app = GmApp(open_path=game.path)
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            assert app.game.scenario.dangers[0].name == "Hag"

    asyncio.run(scenario())


def heckboy_game(*dangers: tuple[str, DangerClass, Difficulty], rng=None) -> GmGame:
    """A Heckboy game with ``dangers`` in its scene."""
    game = GmGame(rng=rng)
    game.start_new(Genre.HECKBOY)
    for name, danger_class, difficulty in dangers:
        game.add_danger(name, danger_class, difficulty)
    return game


ZEUS = ("Zeus", DangerClass.TITAN, Difficulty.MEGA)
BRUTE = ("", DangerClass.BRUTE, Difficulty.HEAVY)


def run_gm(scenario, game: GmGame) -> None:
    """Start the GM's screen headless on ``game`` and run ``scenario(app, pilot)``."""

    async def main():
        app = GmApp(game=game)
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            await scenario(app, pilot)

    asyncio.run(main())


def test_an_added_danger_shows_its_loadout_and_activates():
    async def scenario(app, pilot):
        app.query_one("#new-danger-name", Input).value = "Zeus"
        app.query_one("#danger-class", Select).value = DangerClass.TITAN
        app.query_one("#difficulty", Select).value = Difficulty.MEGA
        await click(app, pilot, "#add-danger")
        assert (app.game.scene.dangers[0].name, app.game.scene.threshold) == ("Zeus", 16)
        assert app.query_one("#loadout", DataTable).row_count == 6

        await pilot.press("ctrl+r")
        assert app.game.last_activation.ability == Ability.DOMINATE
        await click(app, pilot, "#commit-hits")
        assert app.game.scene.progress == 1

    run_gm(scenario, heckboy_game(rng=ScriptedRandom([4, 2, 5])))


def test_a_second_danger_offers_whose_loadout_to_roll_on():
    async def scenario(app, pilot):
        assert app.query_one("#acting-row").display
        app.query_one("#acting", Select).value = 1
        await pilot.pause()
        assert app.game.scene.acting == app.game.scene.dangers[1].id
        await click(app, pilot, "#remove-danger-1")
        assert (app.game.scene.acting, len(app.game.scene.dangers)) == (None, 1)

    run_gm(scenario, heckboy_game(ZEUS, BRUTE))


def test_a_kit_change_asks_first_and_undo_brings_the_kit_back():
    async def scenario(app, pilot):
        app.query_one("#genre", Select).value = Genre.CORE
        await pilot.pause()
        assert app.screen.query("#save-first")
        await pilot.click("#keep-scene")
        await pilot.pause()
        assert app.game.genre == Genre.CORE
        assert app.game.scene.dangers == ()
        await click(app, pilot, "#undo")
        assert app.game.genre == Genre.HECKBOY
        assert app.query_one("#genre", Select).value == Genre.HECKBOY
        assert app.query_one("#danger-row-0").display

    run_gm(scenario, heckboy_game(ZEUS))


def test_the_scenario_tab_edits_the_sheet():
    async def scenario():
        app = GmApp()
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            app.query_one("#genre").focus()
            await pilot.press("a")
            assert app.query_one("#details", TabbedContent).active == "tab-scenario"
            app.query_one("#waypoints-3", Input).value = "The old bus depot"
            app.query_one("#new-scenario-danger-name", Input).value = "Colossus"
            await click(app, pilot, "#add-scenario-danger")
            assert app.game.scenario.waypoints[3] == "The old bus depot"
            assert app.game.scenario.dangers[0].name == "Colossus"
            app.query_one("#scenario-danger-difficulty-0", Select).value = Difficulty.MEGA
            await pilot.pause()
            assert app.game.scenario.dangers[0].difficulty == Difficulty.MEGA

    asyncio.run(scenario())


def test_a_scenario_danger_without_a_standing_keeps_none():
    async def scenario():
        app = GmApp()
        async with app.run_test(size=(120, 50)) as pilot:
            app.query_one("#genre", Select).value = Genre.BALL_SEASON
            await pilot.pause()
            app.act(lambda: app.game.add_scenario_danger("Hag", DangerClass.BRUTE, Difficulty.HEAVY))
            app.query_one("#scenario-danger-difficulty-0", Select).value = Difficulty.MEGA
            await pilot.pause()
            assert app.game.scenario.dangers[0].standing is None

    asyncio.run(scenario())


def test_the_scene_tab_starts_a_scene_from_the_scenario():
    async def scenario():
        app = GmApp()
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            assert not app.query_one("#start-scene-row").display
            app.query_one("#new-scenario-danger-name", Input).value = "Colossus"
            await click(app, pilot, "#add-scenario-danger")
            app.query_one("#scenario-danger-description-0", TextArea).load_text("Wades ashore.")
            app.query_one("#new-scenario-danger-name", Input).value = "Moth Choir"
            await click(app, pilot, "#add-scenario-danger")
            await pilot.press("e")
            await click(app, pilot, "#start-scene")
            assert text(app, "#scene-danger-text") == "Wades ashore."
            assert app.query_one("#end-scene", Button).disabled
            app.query_one("#amount", Select).value = 6
            await click(app, pilot, "#commit-hits")
            await click(app, pilot, "#commit-hits")
            assert not app.query_one("#end-scene", Button).disabled
            await click(app, pilot, "#end-scene")
            assert app.query_one("#scenario-scene", Select).value == 1

    asyncio.run(scenario())


def test_exporting_the_scenario_asks_before_replacing_a_file(tmp_path):
    path = tmp_path / "sheet.md"
    path.write_text("keep me", encoding="utf-8")

    async def scenario():
        app = GmApp()
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            app.query_one("#scenario-title", Input).value = "The Ferry"
            app.query_one("#scenario-path", Input).value = str(path)
            await click(app, pilot, "#export-scenario")
            await pilot.click("#cancel-session")
            await pilot.pause()
            assert path.read_text(encoding="utf-8") == "keep me"
            await click(app, pilot, "#export-scenario")
            await pilot.click("#confirm-session")
            await pilot.pause()
            assert path.read_text(encoding="utf-8") != "keep me"

    asyncio.run(scenario())

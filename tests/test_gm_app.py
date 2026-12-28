import asyncio

import pytest
from helpers import ScriptedRandom, click, text
from textual.widgets import (
    Button,
    Collapsible,
    DataTable,
    Input,
    Select,
    TabbedContent,
    TextArea,
)

from wid.dangers import Complexity, DangerClass, Difficulty
from wid.gm import GmGame
from wid.gm_formatting import NO_DANGER_HINT, task_strain_line
from wid.profiles import Genre
from wid.ui.gm_app import GmApp

pytestmark = pytest.mark.ui


def test_the_gm_screen_starts_without_a_message():
    async def scenario():
        app = GmApp()
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            assert text(app, "#feedback") == ""

    asyncio.run(scenario())


def test_a_file_opened_at_start_keeps_its_message(tmp_path):
    game = GmGame()
    game.add_scenario_danger("Hag", DangerClass.BRUTE, Difficulty.HEAVY)
    game.name = "Friday"
    game.path = str(tmp_path / "gm.json")
    game.save()

    async def scenario():
        app = GmApp(open_path=game.path)
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            assert text(app, "#feedback") != ""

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


async def change_kit(app, pilot, genre: Genre) -> None:
    """Choose ``genre`` and answer the kit question with Keep scene."""
    app.query_one("#genre", Select).value = genre
    await pilot.pause()
    await pilot.click("#keep-scene")
    await pilot.pause()


def test_cancelling_load_closes_the_dialog():
    async def scenario(app, pilot):
        await click(app, pilot, "#load-session")
        await pilot.click("#cancel-load")
        assert len(app.screen_stack) == 1

    run_gm(scenario, GmGame())


def test_a_kit_with_its_own_class_offers_it():
    async def scenario(app, pilot):
        assert app.query_one("#reference-section", Collapsible).collapsed
        assert app.query_one("#class-reference", DataTable).get_row_at(4)[0] == "Titan"
        assert [kind for _, kind in app.query_one("#danger-class", Select)._options][-1] == (
            DangerClass.TITAN
        )

    run_gm(scenario, heckboy_game())


def test_an_added_danger_shows_its_summary_and_loadout_and_activates():
    async def scenario(app, pilot):
        assert app.query_one("#raise-threshold", Button).disabled
        app.query_one("#new-danger-name", Input).value = "Zeus"
        app.query_one("#danger-class", Select).value = DangerClass.TITAN
        app.query_one("#difficulty", Select).value = Difficulty.MEGA
        await click(app, pilot, "#add-danger")
        assert text(app, "#danger-summary-0") == "Zeus: Mega Titan — threshold 16, 2 hits to pass"
        assert app.query_one("#new-danger-name", Input).value == ""
        assert app.query_one("#loadout", DataTable).row_count == 6
        assert text(app, "#loadout-heading") == "Loadout: Zeus (Mega Titan)"
        assert not app.query_one("#acting-row").display

        await pilot.press("ctrl+r")
        assert text(app, "#activation").startswith("Zeus (Mega Titan) activates (4, 2, 5)")
        await click(app, pilot, "#commit-hits")
        assert "progress 1" in text(app, "#scene-summary")

    run_gm(scenario, heckboy_game(rng=ScriptedRandom([4, 2, 5])))


def test_a_second_danger_offers_whose_loadout_to_roll_on():
    async def scenario(app, pilot):
        assert app.query_one("#acting-row").display
        app.query_one("#acting", Select).value = 1
        await pilot.pause()
        assert text(app, "#loadout-heading") == "Loadout: Danger 2 (Heavy Brute)"
        await click(app, pilot, "#remove-danger-1")
        assert text(app, "#loadout-heading") == "Loadout: Zeus (Mega Titan)"
        assert not app.query_one("#danger-row-1").display

    run_gm(scenario, heckboy_game(ZEUS, BRUTE))


def test_task_strain_shows_in_the_feedback_line():
    async def scenario(app, pilot):
        app.query_one("#task", Select).value = Complexity.HIGH
        await click(app, pilot, "#task-strain")
        assert text(app, "#feedback") == task_strain_line(Complexity.HIGH, app.game.scene.pc_count)

    run_gm(scenario, GmGame())


def test_a_kit_change_asks_first_and_undo_brings_the_kit_back():
    async def scenario(app, pilot):
        app.query_one("#genre", Select).value = Genre.CORE
        await pilot.pause()
        assert app.screen.query("#save-first")
        await pilot.click("#keep-scene")
        await pilot.pause()
        assert app.game.genre == Genre.CORE
        assert text(app, "#scene-summary") == NO_DANGER_HINT
        await click(app, pilot, "#undo")
        assert app.game.genre == Genre.HECKBOY
        assert app.query_one("#genre", Select).value == Genre.HECKBOY
        assert app.query_one("#danger-row-0").display

    run_gm(scenario, heckboy_game(ZEUS))


def test_a_kits_tracker_shows_in_that_kit_only():
    async def scenario(app, pilot):
        await change_kit(app, pilot, Genre.THIS_ISNT_HAPPENING)
        assert app.query_one("#barricade-row").display
        assert not app.query_one("#revelations-field").display
        await click(app, pilot, "#barricade-up")
        assert app.game.scene.barricade == 1
        await change_kit(app, pilot, Genre.CORE)
        assert not app.query_one("#barricade-row").display
        assert app.game.scene.barricade == 0

    # With a Danger in the scene there is something to lose, so each kit change asks.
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
            summary = "Colossus: Heavy Brute — threshold 8, 1 hit to pass"
            assert text(app, "#scenario-danger-summary-0") == summary
            app.query_one("#pc-count", Select).value = 3
            await pilot.pause()
            assert "threshold 6" in text(app, "#scenario-danger-summary-0")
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


def test_importing_a_file_of_two_scenarios_asks_which(tmp_path):
    path = tmp_path / "sheets.md"
    path.write_text("# One\n\n### Bear\n*Heavy Brute*\n\n# Two\n\n### Wolf\n*Boss Swarm*\n")

    async def scenario():
        app = GmApp()
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            app.query_one("#scenario-path", Input).value = str(path)
            await click(app, pilot, "#import-scenario")
            await pilot.click("#scenario-1")
            await pilot.pause()
            assert text(app, "#feedback") == "Imported the scenario Two."
            assert text(app, "#scenario-danger-summary-0").startswith("Wolf: Boss Swarm")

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

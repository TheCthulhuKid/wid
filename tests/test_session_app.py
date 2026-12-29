import asyncio
from random import Random

import pytest
from helpers import click, load_game, read_saved, run_app, start_game
from textual.widgets import Input, Select, TextArea

from wid.game import Game
from wid.gm import GmGame
from wid.profiles import Genre
from wid.sessions import CharacterDetails
from wid.ui.app import RollerApp
from wid.ui.dialogs import ConfirmSessionAction

pytestmark = pytest.mark.ui


def test_a_saved_game_loads_with_its_draft_and_history(tmp_path):
    path = tmp_path / "oldheart.json"
    details = {"name": "Ada 🎲", "looks": "Red coat", "nature": "Curious"}
    notes = "# Ada\n\n**Keep** the map.\n"
    game = Game(rng=Random(4))
    game.change_kit(Genre.OLDHEART)
    game.start_game((3, 1, 2))
    game.roll()
    game.character = CharacterDetails(**details)
    game.notes = notes
    game.next_test = game.next_test.replace(fear_level=3, reroll_selection=(1,))
    game.name = "A dangerous evening"
    game.path = str(path)
    game.save()

    async def scenario():
        loaded = RollerApp(rng=Random(9))
        async with loaded.run_test(size=(100, 40)) as pilot:
            loaded.query_one("#session-path", Input).value = str(path)
            await load_game(loaded, pilot)
            assert loaded.session.model_dump() == game.session.model_dump()
            assert loaded.history == game.history
            assert loaded.query_one("#fear", Select).value == 3
            assert loaded.selected_dice() == {1}
            assert loaded.sub_title == "A dangerous evening"
            for field, value in details.items():
                assert loaded.query_one(f"#character-{field}", Input).value == value
            assert loaded.query_one("#session-notes", TextArea).text == notes

    asyncio.run(scenario())


def test_a_game_left_unsaved_is_offered_back_on_start(tmp_path):
    recovery = tmp_path / "recovery.json"
    left = Game(rng=Random(1), recovery_path=recovery)
    left.start_game((1, 2, 3))
    left.roll()
    left.keep_recovery()

    async def scenario():
        app = RollerApp(recovery_path=recovery)
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            await pilot.click("#confirm-session")
            await pilot.pause()
            assert app.session.model_dump() == left.session.model_dump()

    asyncio.run(scenario())


def test_an_app_given_a_game_shows_it_and_offers_no_recovery(tmp_path):
    game = Game(recovery_path=tmp_path / "recovery.json")
    game.start_game((1, 2, 3))
    game.name = "Friday"
    game.path = str(tmp_path / "game.json")
    game.save()
    game.recovery_path.write_text("{}", encoding="utf-8")

    async def scenario():
        app = RollerApp(game=game)
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            assert app.query_one("#session-name", Input).value == "Friday"
            assert len(app.screen_stack) == 1

    asyncio.run(scenario())


def test_load_and_save_ask_before_replacing(tmp_path, saved_session_factory):
    path = tmp_path / "session.json"
    saved_session_factory().save(path)
    original_file = path.read_bytes()

    async def scenario():
        app = RollerApp(rng=Random(1))
        async with app.run_test(size=(100, 40)) as pilot:
            await start_game(app, pilot)
            await pilot.press("ctrl+r")
            before = app.session.model_dump()
            app.query_one("#session-path", Input).value = str(path)
            app.query_one("#session-name", Input).value = "Replacement"
            await load_game(app, pilot)
            await pilot.click("#cancel-session")
            assert app.session.model_dump() == before

            await click(app, pilot, "#save-session")
            await pilot.click("#cancel-session")
            assert path.read_bytes() == original_file
            await click(app, pilot, "#save-session")
            await pilot.click("#confirm-session")
            assert read_saved(path).name == "Replacement"

    asyncio.run(scenario())


async def ask_for_heckboy(app, pilot, answer: str) -> None:
    """Play a roll so there is something to lose, choose Heckboy and answer the kit question."""
    await start_game(app, pilot)
    await pilot.press("ctrl+r")
    app.query_one("#genre", Select).value = Genre.HECKBOY
    await pilot.pause()
    await pilot.click(answer)
    await pilot.pause()


def test_a_cancelled_kit_change_keeps_the_kit():
    async def scenario(app, pilot):
        await ask_for_heckboy(app, pilot, "#cancel-session")
        assert app.query_one("#genre", Select).value == Genre.CORE

    run_app(scenario, rng=Random(1))


def test_save_first_saves_the_game_then_starts_the_new_kit(tmp_path):
    async def scenario(app, pilot):
        app.query_one("#session-name", Input).value = "Friday"
        app.query_one("#session-path", Input).value = str(tmp_path / "game.json")
        await ask_for_heckboy(app, pilot, "#save-first")
        assert (tmp_path / "game.json").is_file()
        assert app.genre == Genre.HECKBOY
        assert app.query_one("#session-path", Input).value == ""

    run_app(scenario, rng=Random(1))


def test_quit_asks_when_the_other_role_has_unsaved_changes():
    async def scenario(app, pilot):
        app.other_game = GmGame()
        app.other_game.notes = "The ferry leaves at nine."
        await pilot.press("ctrl+q")
        await pilot.press("ctrl+q")
        assert isinstance(app.screen, ConfirmSessionAction)
        assert len(app.screen_stack) == 2
        await pilot.click("#cancel-session")
        assert app.is_running

    run_app(scenario)

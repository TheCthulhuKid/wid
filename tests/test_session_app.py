import asyncio
from random import Random

import pytest
from helpers import click, load_game, read_saved, run_app, start_game, text
from textual.widgets import Button, Input, Select, TextArea

from wid.formatting import QUIT_QUESTION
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
            assert app.screen.query_one("#cancel-session", Button).label.plain == "Start fresh"
            await pilot.click("#confirm-session")
            await pilot.pause()
            assert app.session.model_dump() == left.session.model_dump()
            assert text(app, "#feedback").startswith("Restored the game")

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


def test_typing_reaches_the_recovery_copy_after_a_pause(tmp_path):
    recovery = tmp_path / "recovery.json"

    async def scenario():
        app = RollerApp(recovery_path=recovery)
        app.TYPING_PAUSE = 0.1
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            app.act(lambda: app.game.start_game((1, 2, 3)))
            app.query_one("#session-notes", TextArea).load_text("Keep the map.")
            await pilot.pause(0.3)
            assert "Keep the map." in recovery.read_text(encoding="utf-8")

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
            await pilot.press("ctrl+r")
            await pilot.press("ctrl+q")
            assert app.screen.message == QUIT_QUESTION
            await pilot.click("#cancel-session")
            assert app.is_running

    asyncio.run(scenario())


def test_new_character_and_a_new_kit_clear_the_screen(tmp_path):
    async def scenario():
        app = RollerApp(rng=Random(1))
        async with app.run_test(size=(100, 40)) as pilot:
            await start_game(app, pilot)
            app.query_one("#character-name", Input).value = "Ada"
            app.query_one("#session-path", Input).value = "game.json"
            await pilot.press("ctrl+r")
            await click(app, pilot, "#new-character")
            await pilot.click("#confirm-session")
            await pilot.pause()
            assert app.query_one("#character-name", Input).value == ""
            assert app.query_one("#start-game", Button).display
            assert app.query_one("#session-path", Input).value == "game.json"
            app.query_one("#genre", Select).value = Genre.HECKBOY
            await pilot.pause()
            await pilot.click("#cancel-session")
            await pilot.pause()
            assert app.query_one("#genre", Select).value == Genre.CORE
            app.query_one("#genre", Select).value = Genre.HECKBOY
            await pilot.pause()
            await pilot.click("#save-first")
            await pilot.pause()
            assert text(app, "#feedback") == "Name the session before saving."
            assert app.query_one("#genre", Select).value == Genre.CORE
            await start_game(app, pilot)
            app.query_one("#session-name", Input).value = "Friday"
            app.query_one("#session-path", Input).value = str(tmp_path / "game.json")
            app.query_one("#genre", Select).value = Genre.HECKBOY
            await pilot.pause()
            await pilot.click("#save-first")
            await pilot.pause()
            assert (tmp_path / "game.json").is_file()
            assert app.query_one("#session-path", Input).value == ""
            assert text(app, "#feedback") == "New Heckboy game started."

    asyncio.run(scenario())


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


def test_quitting_without_saving_drops_both_recovery_copies(tmp_path):
    other = GmGame(recovery_path=tmp_path / "gm.json")
    other.notes = "The ferry leaves at nine."
    other.keep_recovery()

    async def scenario(app, pilot):
        app.other_game = other
        await start_game(app, pilot)
        await pilot.press("ctrl+q")
        await pilot.click("#confirm-session")
        assert not list(tmp_path.iterdir())

    run_app(scenario, recovery_path=tmp_path / "player.json")


def test_the_kit_question_opens_in_the_middle():
    async def scenario(app, pilot):
        app.query_one("#session-notes", TextArea).load_text("Keep the map.")
        app.query_one("#genre", Select).value = Genre.HECKBOY
        await pilot.pause()
        assert app.screen.query_one("#confirmation").region.x > 0

    run_app(scenario)

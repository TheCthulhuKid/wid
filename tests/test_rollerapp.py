import asyncio

import pytest
from helpers import ScriptedRandom, change_genre, click, start_game
from textual.widgets import Button, Checkbox, Input, Select

from wid.profiles import Genre
from wid.ui.app import RollerApp

pytestmark = pytest.mark.ui


def test_a_roll_with_options_and_an_item():
    async def scenario():
        app = RollerApp(rng=ScriptedRandom([1, 2, 3, 4, 6]))
        async with app.run_test(size=(120, 50)) as pilot:
            await start_game(app, pilot, (2, 1, 3))
            app.query_one("#assisted", Checkbox).value = True
            app.query_one("#expertise", Checkbox).value = True
            app.query_one("#name-appropriate_item", Input).value = "Sword"
            await pilot.pause()
            await click(app, pilot, "#roll-attribute-0")
            result = app.session.current_result
            assert (len(result.dice), result.request.attribute_rank, result.totals.hits) == (5, 2, 3)
            assert not app.query_one("#assisted", Checkbox).value
            assert not app.query_one("#expertise", Checkbox).value
            app.query_one("#item-target", Select).value = 1
            await pilot.pause()
            await click(app, pilot, "#apply-appropriate_item")
            assert app.session.current_result.dice[1].bonus == 1
            assert app.query_one("#apply-appropriate_item", Button).disabled

    asyncio.run(scenario())


def test_tech_is_used_on_the_picked_die_and_sacrificed():
    async def scenario():
        app = RollerApp(rng=ScriptedRandom([1] * 12))
        async with app.run_test(size=(120, 60)) as pilot:
            await change_genre(app, pilot, Genre.SECOND_CONTACT)
            await start_game(app, pilot, (1, 3, 2))
            await click(app, pilot, "#roll-attribute-0")
            app.query_one("#tech-name-0", Input).value = "Translator"
            app.query_one("#item-target", Select).value = 1
            await pilot.pause()
            await click(app, pilot, "#use-tech-0")
            assert app.session.current_result.dice[1].bonus == 4
            await click(app, pilot, "#sacrifice-tech-0")
            assert app.session.tech.pieces[0].strength == 0

    asyncio.run(scenario())


def test_oldheart_rerolls_selected_dice_for_corruption():
    async def scenario():
        app = RollerApp(rng=ScriptedRandom([1, 2, 3, 4, 6, 1]))
        async with app.run_test(size=(120, 50)) as pilot:
            await change_genre(app, pilot, Genre.OLDHEART)
            await start_game(app, pilot)
            await pilot.press("ctrl+r")
            app.query_one("#reroll-die-0", Checkbox).value = True
            await pilot.pause()
            await click(app, pilot, "#reroll-button")
            assert app.session.current_result.dice[0].raw == 6
            assert (app.session.total_corruption, app.session.manifestations) == (1, ("",))

    asyncio.run(scenario())

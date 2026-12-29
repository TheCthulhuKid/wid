import asyncio

import pytest
from helpers import ScriptedRandom, click, start_game
from textual.widgets import Button

from wid.profiles import PROFILES, Genre
from wid.ui.app import RollerApp

pytestmark = pytest.mark.ui


def test_each_attribute_button_rolls_its_rank_and_ctrl_r_repeats_it():
    async def scenario():
        app = RollerApp(rng=ScriptedRandom([4] * 16))
        async with app.run_test(size=(100, 35)) as pilot:
            assert app.query_one("#roll-attribute-0", Button).disabled
            await start_game(app, pilot, (3, 1, 2))
            for index, (attribute, rank) in enumerate(
                zip(PROFILES[Genre.CORE].attributes, (3, 1, 2), strict=True)
            ):
                await click(app, pilot, f"#roll-attribute-{index}")
                request = app.session.current_result.request
                assert (request.attribute, request.attribute_rank) == (attribute, rank)
            await pilot.press("ctrl+r")
            assert app.session.current_result.request.attribute == "Reasoning"

    asyncio.run(scenario())

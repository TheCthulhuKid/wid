import asyncio

import pytest
from helpers import change_genre, reveal

from wid.profiles import Genre
from wid.rolls import Standing, standing_tier
from wid.ui.app import RollerApp
from wid.ui.widgets import StandingTrack


def test_standing_starts_reputable_and_stays_on_the_track(session_factory):
    session = session_factory(Genre.BALL_SEASON)
    assert session.standing == 2
    assert [standing_tier(dot) for dot in range(5)] == [
        Standing.ESTEEMED,
        Standing.REPUTABLE,
        Standing.REPUTABLE,
        Standing.REPUTABLE,
        Standing.SCANDALOUS,
    ]
    assert session.set_standing(4) == 4
    for outside in (-1, 5):
        with pytest.raises(ValueError):
            session.set_standing(outside)
    assert session.standing == 4
    with pytest.raises(ValueError):
        session_factory().set_standing(0)


@pytest.mark.ui
def test_track_moves_by_keys_and_clicks_for_ball_season_only():
    async def scenario():
        app = RollerApp()
        async with app.run_test(size=(120, 50)) as pilot:
            assert not app.query_one("#standing-field").display
            assert not app.query_one("#target-standing-row").display
            await change_genre(app, pilot, Genre.BALL_SEASON)
            assert app.query_one("#target-standing-row").display
            track = await reveal(app, pilot, "#standing")
            assert str(track.render()).startswith("○ ○ ● ○ ○")
            track.focus()
            await pilot.press("left", "left")
            assert app.session.standing == 0
            assert str(track.render()).startswith("● ○ ○ ○ ○")
            await pilot.click(StandingTrack, offset=(8, 0))
            assert app.session.standing == 4
            assert str(track.render()).startswith("○ ○ ○ ○ ●")
            await change_genre(app, pilot, Genre.CORE)
            assert not app.query_one("#standing-field").display
            assert track.standing == 2

    asyncio.run(scenario())

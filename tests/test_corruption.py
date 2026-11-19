import asyncio
from random import Random

import pytest
from helpers import ScriptedRandom, change_genre, click, start_game, text
from textual.widgets import Input, Select

from wid.formatting import check_summary
from wid.game import Game
from wid.profiles import Genre
from wid.rolls import RollRequest, manifestation_check
from wid.ui.app import RollerApp

KIT = Genre.OLDHEART


def test_a_check_manifests_when_the_total_is_at_or_under_the_score():
    assert manifestation_check(2, 5, ScriptedRandom([2, 3])).triggered
    assert not manifestation_check(2, 5, ScriptedRandom([3, 3])).triggered


def test_corruption_is_gained_with_a_check_until_the_character_succumbs(session_factory):
    session = session_factory(KIT)
    check = session.add_corruption(2, rng=ScriptedRandom([1, 1]))
    assert (session.total_corruption, check.score, check.triggered) == (2, 2, True)
    assert len(session.manifestations) == 1
    session.add_manifestation()
    session.add_corruption(1, rng=ScriptedRandom([1]))
    assert session.succumbed
    check = session.add_corruption(1, rng=ScriptedRandom([1]))
    assert len(session.manifestations) == 3
    assert check_summary(check).endswith("no effect: the character has already succumbed")
    with pytest.raises(ValueError, match="Core WiD has no Corruption"):
        session_factory().add_corruption(1, rng=Random(0))


def test_manifestations_change_depravity_and_hospitality_pools():
    def pool(attribute, manifestations, fear=0):
        request = RollRequest(
            profile_id=KIT, attribute=attribute, manifestations=manifestations, fear_level=fear
        )
        return request.pool_size

    assert pool("Depravity", 2) == 6
    # Hospitality loses dice, down to a floor of 1d6.
    assert pool("Hospitality", 3, fear=3) == 1


@pytest.mark.ui
def test_gaining_corruption_by_hand_checks_and_shows_manifestations():
    async def scenario():
        app = RollerApp(rng=ScriptedRandom([1, 1, 6, 6]))
        async with app.run_test(size=(120, 50)) as pilot:
            assert not app.query_one("#corruption-field").display
            await change_genre(app, pilot, KIT)
            await start_game(app, pilot)
            app.query_one("#corruption-amount", Select).value = 2
            await click(app, pilot, "#gain-corruption")
            assert text(app, "#corruption-status") == "Corruption 2 — 1 of 3 manifestations"
            assert str(app.history[-1]).startswith("Gained 2 Corruption. Manifestation check")
            await click(app, pilot, "#avoid-strain")
            assert str(app.history[-1]).startswith(
                "Avoided 2 strain on a task: gained 2 Corruption."
            )
            assert text(app, "#corruption-status") == "Corruption 4 — 1 of 3 manifestations"
            assert not app.query_one("#manifestation-name-0", Input).disabled
            app.query_one("#manifestation-name-0", Input).value = "Scaly arm"
            await pilot.pause()
            assert app.session.manifestations == ("Scaly arm",)
            app.game.next_test = app.game.next_test.replace(tested_attribute="Depravity")
            app.update_preview()
            assert "Depravity +1d6, Hospitality -1d6" in text(app, "#pool")
            await click(app, pilot, "#remove-manifestation")
            assert app.session.manifestations == ()
            assert app.query_one("#manifestation-name-0", Input).value == ""

    asyncio.run(scenario())


def test_corruption_beyond_the_choices_is_refused():
    game = Game()
    game.change_kit(KIT)
    with pytest.raises(ValueError, match="Gain 1 to 6 Corruption"):
        game.gain_corruption(1_000_000)


def test_a_wound_is_recovered_once_per_scenario(session_factory):
    session = session_factory(KIT)
    session.add_manifestation()
    session.strain = session.strain.take_wound().take_wound()
    session.recover_wound()
    assert session.strain.boxes[3] and not session.strain.boxes[7]
    assert session.strain.boxes[6]
    with pytest.raises(ValueError, match="already recovered this scenario"):
        session.recover_wound()
    session.set_wound_recovered(False)
    session.recover_wound()
    assert not session.strain.boxes[3]


def test_a_wound_needs_a_manifestation(session_factory):
    session = session_factory(KIT)
    session.strain = session.strain.take_wound()
    with pytest.raises(ValueError, match="needs a manifestation"):
        session.recover_wound()

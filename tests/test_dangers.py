import pytest
from helpers import ScriptedRandom

from wid.dangers import (
    TARGETS,
    Ability,
    Complexity,
    Danger,
    DangerClass,
    Difficulty,
    Scene,
    Standing,
    activate,
    classes_for,
)
from wid.profiles import Genre

BRUTE = Danger(danger_class=DangerClass.BRUTE, difficulty=Difficulty.HEAVY)
TITAN = Danger(id=1, name="Zeus", danger_class=DangerClass.TITAN, difficulty=Difficulty.MEGA)
SCHEMER = Danger(danger_class=DangerClass.SCHEMER, difficulty=Difficulty.BOSS)
ESTEEMED = SCHEMER.replace(standing=Standing.ESTEEMED)
# Three PCs against both: 6 for the Brute, 12 for the Titan, and 2 raised by the GM.
SCENE = Scene(pc_count=3, dangers=(BRUTE, TITAN), next_id=2, hostile=True).raise_threshold(2)


def test_a_dangers_threshold_and_hits_come_from_its_difficulty_and_the_pcs():
    assert BRUTE.threshold(4) == 8
    assert BRUTE.hits_to_pass == 1
    assert TITAN.threshold(3) == 12
    assert TITAN.hits_to_pass == 2
    assert Danger(danger_class=DangerClass.BRUTE, difficulty=Difficulty.PETTY).threshold(3) == 4
    assert [complexity.strain_total(3) for complexity in Complexity] == [3, 6, 9]


def test_a_loadout_takes_dice_4_and_5_from_the_class_and_die_6_from_the_difficulty():
    assert BRUTE.loadout == (
        Ability.HARASS,
        Ability.SCARE,
        Ability.KILL,
        Ability.KILL,
        Ability.KILL,
        Ability.HARASS,
    )
    assert TITAN.loadout[3:] == (Ability.DOMINATE, Ability.DOMINATE, Ability.KILL)


def test_a_kit_adds_its_own_class_to_the_four_of_core():
    assert classes_for(Genre.CORE) == (
        DangerClass.BRUTE,
        DangerClass.SWARM,
        DangerClass.NIGHTMARE,
        DangerClass.DISASTER,
    )
    assert classes_for(Genre.HECKBOY)[-1] == DangerClass.TITAN


def test_a_scene_adds_up_its_thresholds_and_follows_its_strongest_danger():
    assert SCENE.threshold == 6 + 12 + 2
    assert SCENE.strongest == TITAN
    assert SCENE.loadout == TITAN.loadout
    assert SCENE.hits_to_pass == 2


def test_the_gm_can_roll_on_the_weaker_danger():
    chosen = SCENE.with_acting(0)
    # Hits to pass stay the strongest's.
    assert (chosen.loadout, chosen.hits_to_pass) == (BRUTE.loadout, 2)
    assert SCENE.with_acting(1).without(0).acting == TITAN.id
    assert chosen.without(0).acting is None


def test_progress_stops_at_the_threshold_and_comes_down_with_it():
    committed = SCENE.commit(25)
    assert committed.progress == 20
    assert committed.overcome
    assert committed.with_pc_count(1).progress == committed.with_pc_count(1).threshold == 8
    removed = committed.without(1)
    assert removed.dangers == (BRUTE,)
    assert removed.progress == removed.threshold == 8


def test_a_ball_season_danger_has_a_standing():
    scene = Scene(pc_count=2).with_danger(ESTEEMED, Genre.BALL_SEASON)
    assert scene.dangers == (ESTEEMED,)
    assert activate(scene, Genre.BALL_SEASON, ScriptedRandom([1, 1, 1])).attribute == "Propriety"
    with pytest.raises(ValueError):
        Scene().with_danger(BRUTE.replace(standing=Standing.ESTEEMED), Genre.CORE)
    with pytest.raises(ValueError):
        Scene().with_danger(SCHEMER, Genre.CORE)


def test_the_barricade_is_built_in_this_isnt_happening_only():
    walled = Scene().move_barricade(1, Genre.THIS_ISNT_HAPPENING).move_barricade(1, Genre.THIS_ISNT_HAPPENING)
    assert walled.barricade == 2
    with pytest.raises(ValueError):
        Scene().move_barricade(-1, Genre.THIS_ISNT_HAPPENING)
    with pytest.raises(ValueError):
        Scene().move_barricade(1, Genre.CORE)


def test_oldhearts_revelations_advance_to_the_end_of_the_track():
    track = Scene().advance_revelations(Complexity.HIGH.revelation_advance, Genre.OLDHEART)
    track = track.advance_revelations(3, Genre.OLDHEART)
    assert (track.revelation_progress, track.revealed) == (7, 1)
    assert track.advance_revelations(20, Genre.OLDHEART).revelation_progress == 12
    assert track.with_revelations(1, Genre.OLDHEART).revelation_progress == 4
    with pytest.raises(ValueError):
        Scene().advance_revelations(1, Genre.CORE)


def test_another_kit_drops_what_it_lacks():
    core, dropped = SCENE.in_kit(Genre.CORE)
    assert (core.dangers, dropped) == ((BRUTE,), ["Zeus"])
    assert SCENE.in_kit(Genre.HECKBOY) == (SCENE, [])
    everything = Scene(dangers=(ESTEEMED,), next_id=1, barricade=3, revelation_progress=5)
    core, _ = everything.in_kit(Genre.CORE)
    assert (core.dangers, core.barricade, core.revelation_progress) == ((), 0, 0)
    assert not everything.fits(Genre.BALL_SEASON)
    assert everything.in_kit(Genre.BALL_SEASON)[0].fits(Genre.BALL_SEASON)


def test_activation_uses_the_kits_attributes():
    activation = activate(Scene(dangers=(TITAN,), next_id=2), Genre.HECKBOY, ScriptedRandom([4, 2, 5]))
    assert activation.ability == Ability.DOMINATE
    assert activation.target == TARGETS[1]
    assert activation.attribute == "Savvy"
    with pytest.raises(ValueError):
        activate(Scene(), Genre.HECKBOY, ScriptedRandom([1, 1, 1]))

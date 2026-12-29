import json

import pytest
from helpers import ScriptedRandom

from wid.dangers import Ability, DangerClass, Difficulty
from wid.gm import GmGame
from wid.profiles import Genre
from wid.scenario import ScenarioList, Slot
from wid.sessions import GmSave


def heckboy_scene() -> GmGame:
    game = GmGame(rng=ScriptedRandom([4, 2, 5, 3]))
    game.start_new(Genre.HECKBOY)
    game.add_danger("", DangerClass.BRUTE, Difficulty.HEAVY)
    game.add_danger("Zeus", DangerClass.TITAN, Difficulty.MEGA)
    return game


def test_a_scene_commits_activates_and_clashes():
    game = heckboy_scene()
    game.set_pc_count(3)
    game.commit_hits(5)
    assert (game.scene.threshold, game.scene.progress) == (18, 5)
    game.activate()
    assert game.last_activation.ability == Ability.DOMINATE
    game.set_hostile(True)
    game.clash()
    assert game.scene.progress == 8


def test_undo_keeps_the_names_typed_since():
    game = heckboy_scene()
    game.commit_hits(5)
    game.rename_danger(0, "Bear")
    game.undo()
    assert (game.scene.progress, game.scene.dangers[0].name) == (0, "Bear")
    # A name typed after a removal stays on its own Danger when the removal is undone.
    game.remove_danger(0)
    game.rename_danger(0, "Jove")
    game.undo()
    assert [danger.name for danger in game.scene.dangers] == ["Bear", "Jove"]


def test_a_scene_saves_loads_and_recovers(tmp_path):
    game = heckboy_scene()
    game.rename_danger(0, "Bear")
    game.set_pc_count(3)
    game.recovery_path = tmp_path / "gm-recovery.json"
    assert game.keep_recovery() == ""
    recovered = GmGame(recovery_path=game.recovery_path)
    recovered.restore_recovery()
    assert (recovered.genre, recovered.scene) == (game.genre, game.scene)

    game.name, game.path = "Friday", str(tmp_path / "gm.json")
    game.save()
    assert not game.has_unsaved_state()
    loaded = GmGame()
    loaded.load(*loaded.read_save(game.path))
    assert (loaded.genre, loaded.scene, loaded.history) == (game.genre, game.scene, game.history)


def test_the_scenario_saves_loads_and_undoes_with_the_scene(tmp_path):
    game = heckboy_scene()
    game.add_scenario_danger("Colossus", DangerClass.TITAN, Difficulty.MEGA)
    game.add_scenario_danger("", DangerClass.BRUTE, Difficulty.HEAVY)
    game.type_into_scenario({(Slot.TEXT, "title"): "Night Ferry"})
    # Typed text is the GM's: undoing the Danger added before it keeps it.
    game.undo()
    assert (game.scenario.title, len(game.scenario.dangers)) == ("Night Ferry", 1)

    game.name, game.path = "Friday", str(tmp_path / "gm.json")
    game.save()
    loaded = GmGame()
    loaded.load(*loaded.read_save(game.path))
    assert loaded.scenario == game.scenario


def scenario_game() -> GmGame:
    game = GmGame(rng=ScriptedRandom([4, 5, 2]))
    game.add_scenario_danger("The Lantern Man", DangerClass.BRUTE, Difficulty.HEAVY)
    game.add_scenario_danger("Moth Choir", DangerClass.SWARM, Difficulty.BOSS)
    return game


def test_a_scene_started_from_the_scenario_ends_once_overcome():
    game = scenario_game()
    game.start_scene(0)
    with pytest.raises(ValueError):
        game.end_scene()
    game.commit_hits(game.scene.threshold)
    game.end_scene()
    assert game.scene.dangers == ()
    game.start_scene(1)
    assert (game.scene.progress, game.scene.scenario_danger_id) == (0, 1)


def test_a_running_scene_does_not_take_a_danger_added_after_clear_scenario():
    game = scenario_game()
    game.start_scene(0)
    game.clear_scenario()
    game.add_scenario_danger("Stray dog", DangerClass.BRUTE, Difficulty.PETTY)
    assert game.scene_from_scenario is None


def test_a_lost_scene_can_be_undone():
    game = scenario_game()
    game.start_scene(1)
    game.type_scene_notes("Hums.")
    game.lose_scene()
    game.undo()
    assert (game.scene.dangers[0].name, game.scene.notes) == ("Moth Choir", "Hums.")


def test_rolling_on_the_scenario_names_the_entry_the_die_picked():
    game = scenario_game()
    game.type_into_scenario({("waypoints", 3): "The old bus depot"})
    assert "The old bus depot" in game.roll_on(ScenarioList.WAYPOINTS)


def test_an_older_gm_save_upgrades_and_a_newer_one_is_refused():
    game = heckboy_scene()
    data = json.loads(game.saved_session("Friday").model_dump_json())
    # A 0.5.0 file (version 1): no ids, and the heavy difficulty called competent.
    for danger in data["scene"]["dangers"]:
        del danger["id"]
    del data["scene"]["next_id"]
    data["scene"]["dangers"][0]["difficulty"] = "competent"
    assert game.parse_save(json.dumps({**data, "version": 1})).scene == game.scene
    newer = GmSave.model_fields["version"].default + 1
    with pytest.raises(ValueError):
        game.parse_save(json.dumps({**data, "version": newer}))


def test_keep_scene_drops_what_the_kit_lacks_then_start_new():
    game = heckboy_scene()
    game.activate()
    game.keep_scene(Genre.CORE)
    assert (game.genre, len(game.scene.dangers), game.last_activation) == (Genre.CORE, 1, None)
    game.undo()
    assert (game.genre, len(game.scene.dangers)) == (Genre.HECKBOY, 2)
    game.start_new(Genre.OLDHEART)
    assert (game.genre, game.scene.dangers, game.history, game.can_undo) == (Genre.OLDHEART, (), [], False)

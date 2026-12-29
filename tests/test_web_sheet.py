from helpers import ScriptedRandom, act, browser

from wid.dangers import DangerClass, Difficulty
from wid.game import Game
from wid.gm import GmGame
from wid.profiles import PROFILES, Genre

# A control only one kit has, as it appears in the sheet, and the profile flag that shows it.
KIT_CONTROLS = {
    'name="power-name-0"': "has_powers",
    'formaction="/actions/new-scenario"': "has_tech",
    'name="corruption-amount"': "has_corruption",
    'formaction="/actions/standing"': "has_standing",
    'formaction="/actions/spend-resources"': "has_resources",
    'formaction="/actions/recover"': "recovers",
    'formaction="/actions/second-wind"': "has_second_wind",
    'formaction="/actions/build-barricade"': "has_resources",
    'name="target-standing"': "has_standing",
}


def test_each_kit_shows_only_its_own_controls():
    client = browser(Game())
    for genre, profile in PROFILES.items():
        sheet = act(client, "change-kit", genre=genre).text
        # The kit's highlight comes from the page's rule for this data-kit.
        assert f'data-kit="{genre}"' in sheet
        for control, flag in KIT_CONTROLS.items():
            assert (control in sheet) == bool(getattr(profile, flag)), (genre, control)


def test_changing_kit_with_a_game_started_asks_first():
    game = Game(rng=ScriptedRandom([4] * 4))
    client = browser(game)
    act(client, "start-game", rank=["1", "2", "3"])
    act(client, "roll")
    asked = act(client, "change-kit", genre="oldheart").text
    assert 'name="confirm-genre" value="oldheart"' in asked
    assert game.session.profile_id == Genre.CORE
    act(client, "change-kit", **{"confirm-genre": "oldheart"})
    assert game.session.profile_id == Genre.OLDHEART


def test_the_gm_kit_question_offers_keep_scene_and_save_first():
    game = GmGame()
    client = browser(game)
    fields = {"new-danger-name": "Zeus", "danger-class": "brute", "difficulty": "mega"}
    act(client, "add-danger", **fields)
    asked = act(client, "change-kit", genre="oldheart").text
    assert 'name="keep-scene"' in asked and 'name="save-first"' in asked
    sheet = act(client, "change-kit", **{"keep-scene": "oldheart"}).text
    assert game.genre == Genre.OLDHEART
    assert 'formaction="/actions/hits-spent"' in sheet


def test_the_gm_page_edits_the_scenario():
    game = GmGame()
    client = browser(game)
    new = {"new-scenario-danger-class": "brute", "new-scenario-danger-difficulty": "mega"}
    fields = {"scenario-text-title": "Night Ferry", "new-scenario-danger-name": "Colossus", **new}
    act(client, "add-scenario-danger", **fields)
    assert (game.scenario.title, game.scenario.dangers[0].name) == ("Night Ferry", "Colossus")
    kind = {"scenario-kind-0-class": "swarm", "scenario-kind-0-difficulty": "boss"}
    act(client, "change-scenario-danger", index="0", **kind)
    assert game.scenario.dangers[0].danger_class == DangerClass.SWARM
    act(client, "update", **{"scenario-danger-0-description": "Tall."})
    assert game.scenario.dangers[0].description == "Tall."


def test_a_scenario_danger_without_a_standing_shows_no_standing():
    game = GmGame()
    client = browser(game)
    act(client, "change-kit", genre=Genre.BALL_SEASON)
    game.add_scenario_danger("Hag", DangerClass.BRUTE, Difficulty.HEAVY)
    assert '<option value="" selected>' in act(client, "update").text


def test_the_gm_page_uploads_a_scenario_after_asking_which():
    game = GmGame()
    client = browser(game)
    sheets = {"scenario-file": "# One\n\n### Bear\n*Heavy Brute*\n\n# Two\n\n### Wolf\n*Boss Swarm*\n"}
    asked = act(client, "upload-scenario", **sheets).text
    assert 'name="scenario-choice" value="1">Two</button>' in asked
    act(client, "upload-scenario", **{"scenario-choice": "1", **sheets})
    assert game.scenario.title == "Two"
    download = client.get("/scenario.md")
    assert download.headers["content-disposition"] == 'attachment; filename="Two.md"'
    assert download.text.startswith("# Two\n")

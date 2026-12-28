from helpers import ScriptedRandom, act, browser
from textual.color import Color

from wid.dangers import DangerClass, Difficulty
from wid.game import Game
from wid.gm import GmGame
from wid.profiles import PROFILES, Genre
from wid.ui.outcomes import MIN_CONTRAST, contrast_ratio
from wid.web.view import COLOURS, kit_highlight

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


def test_outcome_and_button_colours_stay_readable_in_light_and_dark():
    for scheme, colours in COLOURS.items():
        paper = Color.parse(colours["paper"])
        for outcome in ("hit", "miss", "fumble"):
            ratio = contrast_ratio(Color.parse(colours[outcome]), paper)
            assert ratio >= MIN_CONTRAST, (scheme, outcome)
        for genre in Genre:
            danger, on_danger = kit_highlight(scheme, genre)
            button = contrast_ratio(Color.parse(on_danger), Color.parse(danger))
            assert button >= 4.5, (scheme, genre)


def test_the_notes_preview_renders_markdown_without_raw_html():
    client = browser(Game())
    notes = "# Plan <b>x</b>\n\n[Map](https://example.com) ![The <b>old</b> mill](https://example.com/m.png)"
    sheet = act(client, "update", notes=notes, **{"notes-preview": "on"}).text
    assert "<h1>Plan &lt;b&gt;x&lt;/b&gt;</h1>" in sheet
    assert 'href="https://example.com" target="_blank"' in sheet
    assert "</a> The &lt;b&gt;old&lt;/b&gt; mill</p>" in sheet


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
    sheet = act(client, "add-scenario-danger", **fields).text
    assert "Colossus: Mega Brute — threshold 16, 2 hits to pass" in sheet
    assert 'value="Night Ferry"' in sheet
    kind = {"scenario-kind-0-class": "swarm", "scenario-kind-0-difficulty": "boss"}
    assert "Colossus: Boss Swarm" in act(client, "change-scenario-danger", index="0", **kind).text
    act(client, "update", **{"scenario-danger-0-description": "Tall."})
    assert game.scenario.dangers[0].description == "Tall."


def test_a_scenario_danger_without_a_standing_shows_no_standing():
    game = GmGame()
    client = browser(game)
    act(client, "change-kit", genre=Genre.BALL_SEASON)
    game.add_scenario_danger("Hag", DangerClass.BRUTE, Difficulty.HEAVY)
    assert '<option value="" selected>No standing</option>' in act(client, "update").text


def test_the_gm_page_uploads_a_scenario_after_asking_which():
    game = GmGame()
    client = browser(game)
    sheets = {"scenario-file": "# One\n\n### Bear\n*Heavy Brute*\n\n# Two\n\n### Wolf\n*Boss Swarm*\n"}
    asked = act(client, "upload-scenario", **sheets).text
    assert 'name="scenario-choice" value="1">Two</button>' in asked
    sheet = act(client, "upload-scenario", **{"scenario-choice": "1", **sheets}).text
    assert "Imported the scenario Two." in sheet
    download = client.get("/scenario.md")
    assert download.headers["content-disposition"] == 'attachment; filename="Two.md"'
    assert download.text.startswith("# Two\n")


def test_a_long_history_shows_its_latest_50_entries():
    game = Game()
    for number in range(1, 52):
        game.notice(f"Note {number}.")
    page = browser(game).get("/").text
    assert "Note 51." in page and "Note 2." in page and "Note 1." not in page
    assert "Showing the latest 50 of 51." in page

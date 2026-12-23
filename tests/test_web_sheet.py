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


def test_an_item_and_a_kit_change_through_the_routes(tmp_path):
    game = Game(rng=ScriptedRandom([3, 2, 1, 6, 4, 4, 4, 4]))
    client = browser(game)
    act(client, "start-game", rank=["1", "2", "3"])
    act(client, "roll")
    sheet = act(
        client,
        "apply-bonus",
        kind="appropriate_item",
        die="1",
        **{"name-appropriate_item": "Sword"},
    ).text
    assert game.session.current_result.dice[1].bonus == 1
    assert "Appropriate Item Sword: +1 to die 2" in sheet
    assert "A genre kit lasts the whole game" in act(client, "change-kit", genre="oldheart").text
    act(client, "change-kit", **{"confirm-genre": "oldheart"})
    assert game.session.profile_id == Genre.OLDHEART
    assert game.history == []
    # Save first saves, then changes kit with nothing left to lose.
    act(client, "start-game", rank=["1", "2", "3"])
    act(client, "roll")
    fields = {"session-name": "Friday", "session-path": str(tmp_path / "game.json")}
    asked = act(client, "change-kit", genre="core", **fields).text
    assert 'name="save-first" value="core"' in asked
    sheet = act(client, "change-kit", **{"save-first": "core"}, **fields).text
    assert "Saved Friday to" in sheet and "New Core WiD game started." in sheet
    assert (tmp_path / "game.json").is_file()
    # The question counts what was typed since the sheet was drawn.
    asked = act(client, "new-character", **{"character-name": "Bo"}).text
    assert "Start a new character?" in asked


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
    notes = (
        "# Plan <b>x</b>\n\n[Map](https://example.com) "
        "![The <b>old</b> mill](https://example.com/m.png)"
    )
    sheet = act(client, "update", notes=notes, **{"notes-preview": "on"}).text
    assert "<h1>Plan &lt;b&gt;x&lt;/b&gt;</h1>" in sheet
    assert 'href="https://example.com" target="_blank"' in sheet
    assert "</a> The &lt;b&gt;old&lt;/b&gt; mill</p>" in sheet


def test_bad_fields_are_refused_without_breaking_the_page_or_losing_typing():
    game = Game()
    client = browser(game)
    refused = act(client, "update", fear="7", notes="Keep this")
    assert refused.status_code == 200
    assert "Scared" in refused.text
    assert game.next_test.fear_level == 0
    assert game.notes == "Keep this"
    assert client.get("/").status_code == 200
    game.start_game((1, 2, 3))
    game.roll()
    act(client, "update", die="9")
    assert game.next_test.item_target is None


def test_the_gm_page_runs_a_scene_and_refuses_a_player_save():
    game = GmGame(rng=ScriptedRandom([4, 2, 5]))
    client = browser(game)
    page = client.get("/gm").text
    assert "Activate Danger" in page and "Start game" not in page
    act(client, "change-kit", genre="heckboy")
    sheet = act(
        client,
        "add-danger",
        **{"new-danger-name": "Zeus", "danger-class": "titan", "difficulty": "mega"},
    ).text
    assert "Zeus: Mega Titan — threshold 16, 2 hits to pass" in sheet
    assert "<td>Dominate</td>" in sheet
    sheet = act(client, "activate", **{"danger-name-0": "Jupiter"}).text
    assert "Dominate — PC who acted most recently, defending with Savvy" in sheet
    assert game.scene.dangers[0].name == "Jupiter"
    asked = act(client, "change-kit", genre="core").text
    assert 'name="keep-scene"' in asked and 'name="save-first"' in asked
    sheet = act(client, "change-kit", **{"keep-scene": "core"}).text
    assert "Kit changed to Core WiD. Dropped Jupiter." in sheet
    assert game.genre == Genre.CORE
    assert 'formaction="/actions/hits-spent"' not in sheet
    sheet = act(client, "change-kit", **{"keep-scene": "oldheart"}).text
    assert 'formaction="/actions/hits-spent"' in sheet
    assert "Revelations: 3 of 12 advanced" in act(client, "task-done", task="medium").text
    player_save = Game()
    player_save.start_game((1, 2, 3))
    refused = act(client, "upload", **{"session-file": player_save.save_text()}).text
    assert "start wid without --gm" in refused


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


def test_the_gm_page_starts_a_scenario_scene():
    game = GmGame(rng=ScriptedRandom([4]))
    game.add_scenario_danger("Colossus", DangerClass.BRUTE, Difficulty.HEAVY)
    client = browser(game)
    described = {"scenario-danger-0-description": "Wades ashore."}
    sheet = act(client, "start-scene", **{"scenario-scene": "0", **described}).text
    assert '<p class="scene-danger">Wades ashore.</p>' in sheet
    assert 'formaction="/actions/end-scene" title="Once the scene is overcome" disabled' in sheet
    rolled = act(client, "roll-on", **{"roll-on": "incitement", "scene-notes": "Fled north."})
    assert "Incitement (4): nothing is written there." in rolled.text
    act(client, "commit-hits", amount="6")
    act(client, "commit-hits", amount="6")
    game.add_scenario_danger("Moth Choir", DangerClass.SWARM, Difficulty.BOSS)
    ended = act(client, "end-scene").text
    assert "Scene ended: Colossus" in ended
    assert '<option value="1" selected>' in ended
    assert "Fled north." in game.history[-1].notice


def test_the_gm_page_uploads_a_scenario_after_asking_which():
    game = GmGame()
    client = browser(game)
    sheets = {
        "scenario-file": "# One\n\n### Bear\n*Heavy Brute*\n\n# Two\n\n### Wolf\n*Boss Swarm*\n"
    }
    asked = act(client, "upload-scenario", **sheets).text
    assert 'name="scenario-choice" value="1">Two</button>' in asked
    sheet = act(client, "upload-scenario", **{"scenario-choice": "1", **sheets}).text
    assert "Imported the scenario Two." in sheet
    download = client.get("/scenario.md")
    assert download.headers["content-disposition"] == 'attachment; filename="Two.md"'
    assert download.text.startswith("# Two\n")


def test_enter_in_the_session_file_box_presses_load_session():
    sheet = browser(Game()).get("/").text
    assert 'name="session-path"' in sheet and 'data-enter="/actions/load"' in sheet
    assert '<button formaction="/actions/load">Load session</button>' in sheet


def test_a_long_history_shows_its_latest_50_entries():
    game = Game()
    for number in range(1, 52):
        game.notice(f"Note {number}.")
    page = browser(game).get("/").text
    assert "Note 51." in page and "Note 2." in page and "Note 1." not in page
    assert "Showing the latest 50 of 51." in page

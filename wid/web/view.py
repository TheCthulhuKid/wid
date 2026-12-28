"""What the browser sheet shows: its colours, the notes preview and the template context."""

from collections.abc import Sequence
from dataclasses import dataclass

from markdown_it import MarkdownIt
from markdown_it.common.utils import escapeHtml
from markdown_it.renderer import RendererHTML
from markdown_it.token import Token
from markdown_it.utils import EnvType, OptionsDict

from wid.base_game import BaseGame
from wid.dangers import (
    BARRICADE_MAX,
    DANGERS_MAX,
    PC_MAX,
    PC_MIN,
    REVELATIONS_MAX,
    Complexity,
    Danger,
    DangerClass,
    Difficulty,
    classes_for,
)
from wid.formatting import (
    BARRICADE_SPENDS,
    BONUS_LABELS,
    CHARACTER_LABELS,
    CLASS_REFERENCE_COLUMNS,
    CORRUPTION_AMOUNTS,
    DIFFICULTY_REFERENCE_COLUMNS,
    INCITEMENT_ROLLS,
    LOADOUT_COLUMNS,
    NO_ACTIVATION_HINT,
    NO_RESULT_HINT,
    POWER_LABELS,
    RANKS_HINT,
    REFERENCE_DICE,
    ROLL_ON_LABELS,
    SCENARIO_LIST_LABELS,
    SPEND_LABELS,
    THRESHOLD_AMOUNTS,
    activation_line,
    attribute_label,
    barricade_text,
    class_reference_rows,
    corruption_status,
    costs_line,
    danger_summary,
    danger_title,
    difficulty_reference_rows,
    extra_hits_text,
    loadout_heading,
    loadout_rows,
    pool_line,
    resources_reminder,
    result_text,
    revelations_line,
    scenario_danger_text,
    scene_summary,
    strain_box_name,
    strain_status,
    strain_summary,
    summary_parts,
    tech_slot_label,
    tech_starting_line,
)
from wid.game import Game
from wid.gm import GmGame
from wid.history import history_statistics
from wid.profiles import PROFILES, Genre
from wid.rolls import (
    RANKS,
    RESOURCES_MAX,
    RESOURCES_MIN,
    SCARED_MAX,
    SECOND_WIND_STRAIN,
    STANDING_LABELS,
    STRAIN_ENDINGS,
    BonusKind,
    PowerMode,
    RollSession,
    Standing,
)
from wid.scenario import SCENARIO_DANGERS_MAX, Scenario
from wid.sessions import NAME_MAX, example_path
from wid.web.forms import NeedsConfirmation, slot_field

# The terminal's Danger theme on paper, and a dark variant for dark mode or the page's switch;
# the highlight is the kit's (below). The outcome colours are checked against the paper the dice
# sit on (tests/test_web_sheet.py).
COLOURS = {
    "light": {
        "paper": "#FBF8F1",
        "ink": "#2B2929",
        "band": "#2F2D2D",
        "band-ink": "#FBF8F1",
        "field": "#E6E3EC",
        "rule": "#CFCADB",
        "on-danger": "#FFFFFF",
        "hit": "#2E7D4F",
        "miss": "#8A5A00",
        "fumble": "#B22222",
    },
    "dark": {
        "paper": "#211E26",
        "ink": "#EEE9E0",
        "band": "#141217",
        "band-ink": "#EEE9E0",
        "field": "#2F2B36",
        "rule": "#4A4555",
        "on-danger": "#211E26",
        "hit": "#63C38D",
        "miss": "#E2AA55",
        "fumble": "#EF6A63",
    },
}


# Each kit's highlight per scheme. Text on it is the scheme's own, except where that is too faint
# for a button: Heckboy's orange takes black in light.
HIGHLIGHTS = {
    "light": {genre: profile.highlight for genre, profile in PROFILES.items()},
    "dark": {genre: profile.dark_highlight for genre, profile in PROFILES.items()},
}
ON_HIGHLIGHT = {("light", Genre.HECKBOY): "#000000"}


def kit_highlight(scheme: str, genre: Genre) -> tuple[str, str]:
    """``genre``'s highlight in the scheme and the text that reads on it."""
    on_danger = ON_HIGHLIGHT.get((scheme, genre), COLOURS[scheme]["on-danger"])
    return HIGHLIGHTS[scheme][genre], on_danger


def css_variables(scheme: str) -> str:
    """The scheme's colours, with every kit's highlight as ``--danger-<kit>`` beside them."""
    variables = dict(COLOURS[scheme])
    for genre in Genre:
        danger, on_danger = kit_highlight(scheme, genre)
        variables[f"danger-{genre}"] = danger
        variables[f"on-danger-{genre}"] = on_danger
    return " ".join(f"--{name}: {value};" for name, value in variables.items())


# The sheet's data-kit picks its kit's highlight from the scheme in force, so a sheet swapped in
# for another kit recolours without reloading the page. The selectors go unquoted: the page's
# templates escape quotes, and a kit's id is a plain CSS name.
KIT_RULES = " ".join(
    f"#sheet[data-kit={genre}] {{ --danger: var(--danger-{genre}); --on-danger: var(--on-danger-{genre}); }}"
    for genre in Genre
)


# The terminal renders notes with Textual's "gfm-like" Markdown; the same preset here, with raw
# HTML escaped and images shown as their alt text, so a note can neither inject markup nor fetch
# from the web.
MARKDOWN = MarkdownIt("gfm-like", {"html": False})


def open_links_elsewhere(
    renderer: RendererHTML,
    tokens: Sequence[Token],
    index: int,
    options: OptionsDict,
    env: EnvType,
) -> str:
    # A link in the notes opens a new tab, so following it never leaves the game page.
    tokens[index].attrSet("target", "_blank")
    tokens[index].attrSet("rel", "noopener noreferrer")
    return renderer.renderToken(tokens, index, options, env)


def image_as_text(renderer, tokens, index, options, env) -> str:
    return escapeHtml(renderer.renderInlineAsText(tokens[index].children, options, env))


MARKDOWN.add_render_rule("link_open", open_links_elsewhere)
MARKDOWN.add_render_rule("image", image_as_text)


def notes_html(text: str) -> str:
    return MARKDOWN.render(text)


# Only the newest entries are drawn, as every action redraws the page and a long game would slow
# it down. Export history and Download history have them all.
HISTORY_SHOWN = 50


@dataclass(frozen=True)
class Reply:
    """What one reply shows besides the game itself."""

    message: str = ""
    preview: bool = False
    ask: NeedsConfirmation | None = None
    export_path: str = ""
    other_page: str = ""


def session_context(game: BaseGame, reply: Reply) -> dict[str, object]:
    """What the session block, the history and the question dialog read, on either page."""
    return {
        "game": game,
        "kit": game.profile,
        "kits": PROFILES,
        "message": reply.message,
        "name_max": NAME_MAX,
        "path_example": example_path(),
        "savable": game.savable,
        "history": [str(entry) for entry in reversed(game.history[-HISTORY_SHOWN:])],
        "history_count": len(game.history),
        "statistics": history_statistics(game.history),
        "preview": reply.preview,
        "ask": reply.ask,
        # What the player typed stays; the suggestion only fills an empty box.
        "export_path": reply.export_path or game.default_export_path(),
        "notes_html": notes_html(game.notes) if reply.preview else "",
        "other_page": reply.other_page,
    }


NO_RESULT: dict[str, object] = {
    "result": None,
    "tested_attribute": "",
    "resources": "",
    "reminder": "",
    "result_text": "",
    "totals": [],
    "extra_hits": "",
}


def result_context(session: RollSession) -> dict[str, object]:
    """What the sheet shows of the last roll, or ``NO_RESULT`` before the first one."""
    result = session.current_result
    if result is None:
        return NO_RESULT
    return {
        "result": result,
        "tested_attribute": attribute_label(result),
        "resources": costs_line(
            result,
            total_strain=session.total_strain,
            total_corruption=session.total_corruption,
            tech_pieces=session.tech.pieces if session.tech else None,
        ),
        "reminder": resources_reminder(result),
        "result_text": result_text(result),
        # The totals, each with its outcome for colour; the browser spaces them out instead of "|".
        "totals": [(text, outcome) for text, outcome in summary_parts(result) if outcome],
        "extra_hits": extra_hits_text(result.request.extra_hits),
    }


def sheet_context(game: Game, reply: Reply) -> dict[str, object]:
    """Everything the sheet template reads, worded by the same functions the terminal uses."""
    session = game.session
    return {
        **session_context(game, reply),
        **result_context(session),
        "sheet_template": "sheet.html",
        "session": session,
        "pool": pool_line(game.draft_request(preview=True)),
        "strain_title": strain_summary(session.strain),
        "strain_status": strain_status(session.strain),
        "corruption_status": corruption_status(session),
        "tech_line": tech_starting_line(session.tech),
        "bonus_labels": BONUS_LABELS,
        "item_kinds": (BonusKind.APPROPRIATE_ITEM, BonusKind.INAPPROPRIATE_ITEM),
        "BonusKind": BonusKind,
        "PowerMode": PowerMode,
        "standing_labels": STANDING_LABELS,
        "strain_endings": STRAIN_ENDINGS,
        "resources_min": RESOURCES_MIN,
        "resources_max": RESOURCES_MAX,
        "barricade_spends": BARRICADE_SPENDS,
        "scared_max": SCARED_MAX,
        "second_wind_strain": SECOND_WIND_STRAIN,
        "ranks": RANKS,
        "corruption_amounts": CORRUPTION_AMOUNTS,
        "power_labels": POWER_LABELS,
        "spend_labels": SPEND_LABELS,
        "character_labels": CHARACTER_LABELS,
        "difficulties": tuple(Difficulty),
        "default_difficulty": Difficulty.HEAVY,
        "standings": tuple(Standing),
        "ranks_hint": RANKS_HINT,
        "no_result_hint": NO_RESULT_HINT,
        "tech_slot_label": tech_slot_label,
        "strain_box_name": strain_box_name,
    }


@dataclass(frozen=True)
class DangerRow:
    """One Danger as the GM's page lists it: its line in the scene and its title in a picker."""

    danger: Danger
    summary: str
    title: str


def danger_rows(dangers: Sequence[Danger], pc_count: int) -> list[DangerRow]:
    return [
        DangerRow(danger, danger_summary(danger, index, pc_count), danger_title(danger, index))
        for index, danger in enumerate(dangers)
    ]


def gm_context(game: GmGame, reply: Reply) -> dict[str, object]:
    """Everything the GM page reads: the scene, its Dangers and the last activation."""
    scene = game.scene
    activation = game.last_activation
    return {
        **session_context(game, reply),
        "sheet_template": "gm.html",
        "scene": scene,
        "barricade": barricade_text(scene.barricade),
        "dangers": danger_rows(scene.dangers, scene.pc_count),
        "scene_summary": scene_summary(scene),
        "activation": activation_line(activation) if activation else NO_ACTIVATION_HINT,
        "loadout_columns": LOADOUT_COLUMNS,
        "loadout_heading": loadout_heading(scene),
        "reference_dice": REFERENCE_DICE,
        "reference_tables": (
            (CLASS_REFERENCE_COLUMNS, class_reference_rows(game.genre)),
            (DIFFICULTY_REFERENCE_COLUMNS, difficulty_reference_rows(scene.pc_count)),
        ),
        "loadout_rows": loadout_rows(scene.loadout, game.genre),
        "classes": classes_for(game.genre),
        "difficulties": tuple(Difficulty),
        "complexities": tuple(Complexity),
        "standings": tuple(Standing),
        "default_standing": Standing.REPUTABLE,
        "mismatched_counts": range(scene.pc_count + 1),
        "barricade_max": BARRICADE_MAX,
        "revelations_line": revelations_line(scene),
        "revelation_counts": range(1, REVELATIONS_MAX + 1),
        "revelations_done": scene.revelation_progress >= scene.revelation_total,
        "default_class": DangerClass.BRUTE,
        "default_difficulty": Difficulty.HEAVY,
        "pc_counts": range(PC_MIN, PC_MAX + 1),
        "amounts": THRESHOLD_AMOUNTS,
        "scene_full": len(scene.dangers) >= DANGERS_MAX,
        "scenario": game.scenario,
        "scenario_dangers": danger_rows(game.scenario.dangers, scene.pc_count),
        "scenario_lists": SCENARIO_LIST_LABELS,
        "next_scenario_index": game.next_scenario_index,
        "roll_on_labels": ROLL_ON_LABELS,
        "scene_danger_text": scenario_danger_text(game.scene_from_scenario),
        "incitement_rolls": INCITEMENT_ROLLS,
        "scenario_empty": game.scenario == Scenario(),
        "scenario_full": len(game.scenario.dangers) >= SCENARIO_DANGERS_MAX,
        "field": slot_field,
    }

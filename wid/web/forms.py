"""What the browser sends: the sheet's fields, and the game action each request asks for.

Every action posts the whole sheet form, so the fields are copied into the game first (as the
terminal's ``collect`` does) and the action then runs on an up-to-date game. The player's page
and the GM's page each have their own ``collect`` and action table, sharing the session actions.
"""

from collections.abc import Callable, Sequence
from enum import StrEnum
from functools import partial
from typing import NamedTuple
from urllib.parse import parse_qs

from wid.base_game import BaseGame
from wid.dangers import Complexity, DangerClass, Difficulty
from wid.formatting import (
    GM_KIT_QUESTION,
    NEW_CHARACTER_QUESTION,
    NEW_GAME_QUESTION,
    RECOVERY_QUESTION,
    SCENARIO_CHOICE_QUESTION,
    load_question,
    recovery_decline,
    replace_question,
)
from wid.game import Game, NameField
from wid.gm import GmGame
from wid.profiles import Genre
from wid.rolls import BonusKind, PowerMode, ResourceEffect, Standing
from wid.scenario import ScenarioList, Slot, TypedSlot
from wid.scenario_sheet import ChooseScenario
from wid.sessions import CharacterDetails


class Flag(StrEnum):
    """The form fields an answer sets when its action is sent again."""

    CONFIRM = "confirm"
    OVERWRITE = "overwrite"
    SAVE_FIRST = "save-first"
    NEW_GAME = "confirm-genre"
    KEEP_SCENE = "keep-scene"
    START_NEW = "start-new"


class Answer(NamedTuple):
    """One button of a question: its label, and the field it sends with the action again."""

    label: str
    name: str
    value: str = "1"


REPLACE = (Answer("Replace", Flag.CONFIRM),)
OVERWRITE = (Answer("Replace", Flag.OVERWRITE),)


class NeedsConfirmation(Exception):
    """An action that would replace something; the sheet asks, then sends ``action`` again
    with the chosen answer's field set (the browser's version of the terminal's questions).

    Each of ``answers`` is a button, and ``cancel`` labels the one that only closes the question.
    """

    def __init__(
        self,
        question: str,
        action: str,
        answers: Sequence[Answer],
        *,
        cancel: str = "Cancel",
        carry: dict[str, str] | None = None,
    ):
        super().__init__(question)
        self.question = question
        self.action = action
        self.answers = tuple(answers)
        self.cancel = cancel
        # Fields the page no longer holds that the confirmed action needs again (an upload).
        self.carry = carry or {}


def as_number(name: str, value: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"{name} must be a number.") from None


class SheetForm:
    """The URL-encoded fields of one request.

    Browsers send simple forms URL-encoded, so the standard library reads them. An uploaded save
    comes as text too: the page reads the file and sends it in a field, so no multipart parser
    is needed.
    """

    def __init__(self, body: bytes):
        self.fields = parse_qs(body.decode(), keep_blank_values=True)

    def get(self, name: str) -> str | None:
        values = self.fields.get(name)
        return values[0] if values else None

    def text(self, name: str) -> str:
        return self.get(name) or ""

    def take(self, name: str, apply: Callable[[str], object]) -> None:
        """Pass the field to ``apply``, when the request sent it."""
        if (value := self.get(name)) is not None:
            apply(value)

    def number(self, name: str) -> int:
        return as_number(name, self.text(name))

    def number_or[T](self, name: str, default: T) -> int | T:
        """The field's number, or ``default`` when it was not sent or is empty."""
        return self.number(name) if self.get(name) else default

    def numbers(self, name: str) -> list[int]:
        return [as_number(name, value) for value in self.fields.get(name, [])]

    def ticked(self, name: str) -> bool:
        return name in self.fields

    @property
    def has_sheet(self) -> bool:
        """Whether the sheet came along; only then does an unticked box mean "off"."""
        return "sheet" in self.fields


def take_numbered(form: SheetForm, prefix: str, count: int, apply: Callable[[int, str], object]) -> None:
    """Pass the fields ``prefix-0``, ``prefix-1``... to ``apply``, one per numbered slot."""
    for index in range(count):
        form.take(f"{prefix}-{index}", partial(apply, index))


# The session block's fields, the same on both pages, and the game's attribute for each.
SESSION_FIELDS = {"session-name": "name", "session-path": "path", "notes": "notes"}


def collect_session(game: BaseGame, form: SheetForm) -> None:
    for field, attribute in SESSION_FIELDS.items():
        form.take(field, partial(setattr, game, attribute))


def collect(game: Game, form: SheetForm) -> None:
    """Copy the sheet's fields into the game; fields the request did not send are left alone.

    The typed text goes in first, then the choices are all checked before any is applied, so a
    bad choice (one the page never offers) is refused without losing what the player wrote.
    """
    if not form.has_sheet:
        return
    session = game.session
    details = {field: form.get(f"character-{field}") for field in CharacterDetails.model_fields}
    game.character = game.character.model_copy(
        update={field: value for field, value in details.items() if value is not None}
    )
    collect_session(game, form)
    for kind in BonusKind:
        form.take(f"name-{kind}", partial(game.rename, "bonus", kind))
    # The counts come from the character, so a kit's slots exist only where it has them (Tech in
    # Second Contact, manifestations in Oldheart), and the page sends only its kit's fields.
    slots: dict[NameField, int] = {
        "power": len(session.power_names),
        "manifestation": len(session.manifestations),
        "tech": len(session.tech.pieces) if session.tech else 0,
        "strain": len(session.strain.names),
    }
    for field, count in slots.items():
        take_numbered(form, f"{field}-name", count, partial(game.rename, field))

    options = game.next_test
    game.set_test_options(
        fear_level=form.number_or("fear", options.fear_level),
        assisted=form.ticked("assisted"),
        expertise=form.ticked("expertise"),
        power=PowerMode(form.get("power") or options.power),
        reroll=form.numbers("reroll"),
        item_target=form.number_or("die", options.item_target),
        target_standing=target_standing(form, game),
    )


def target_standing(form: SheetForm, game: Game) -> Standing | None:
    """The tier chosen in Target standing: kept when the page has no such box, none when the
    box says No standing."""
    chosen = form.get("target-standing")
    if chosen is None:
        return game.next_test.target_standing
    return Standing(chosen) if chosen else None


def chosen_kit(form: SheetForm, answers: dict[Flag, str]) -> tuple[Genre, Flag | None]:
    """The kit picked, and the answer to the kit question when one was given.

    The sheet shows the old kit again while asking, so each answer carries the new one.
    """
    for name in (Flag.SAVE_FIRST, *answers):
        if (value := form.get(name)) is not None:
            return Genre(value), name
    return Genre(form.text("genre")), None


def kit_question(question: str, genre: Genre, answers: dict[Flag, str], cancel: str) -> NeedsConfirmation:
    buttons = [Answer("Save first", Flag.SAVE_FIRST, genre)]
    buttons += [Answer(label, name, genre) for name, label in answers.items()]
    return NeedsConfirmation(question, "change-kit", buttons, cancel=cancel)


def save_first(game: BaseGame, form: SheetForm, genre: Genre) -> str:
    """Save before changing kit; a question about replacing the file keeps the kit change."""
    try:
        return save(game, form)
    except NeedsConfirmation as question:
        raise NeedsConfirmation(
            question.question, "change-kit", OVERWRITE, carry={Flag.SAVE_FIRST: genre}
        ) from None


PLAYER_KIT_ANSWERS = {Flag.NEW_GAME: "Start new game"}


def change_kit(game: Game, form: SheetForm) -> str:
    genre, answer = chosen_kit(form, PLAYER_KIT_ANSWERS)
    if genre == game.session.profile_id:
        return ""
    if answer is None and game.has_unsaved_state():
        raise kit_question(NEW_GAME_QUESTION, genre, PLAYER_KIT_ANSWERS, "Keep current game")
    saved = save_first(game, form, genre) if answer == Flag.SAVE_FIRST else ""
    return f"{saved} {game.change_kit(genre)}".strip()


GM_KIT_ANSWERS = {Flag.KEEP_SCENE: "Keep scene", Flag.START_NEW: "Start new"}


def change_gm_kit(game: GmGame, form: SheetForm) -> str:
    """After Save first nothing is left to lose, so the scene is kept, as the terminal does."""
    genre, answer = chosen_kit(form, GM_KIT_ANSWERS)
    if genre == game.genre:
        return ""
    if answer is None and game.has_unsaved_state():
        raise kit_question(GM_KIT_QUESTION, genre, GM_KIT_ANSWERS, "Cancel")
    saved = save_first(game, form, genre) if answer == Flag.SAVE_FIRST else ""
    changed = game.start_new(genre) if answer == Flag.START_NEW else game.keep_scene(genre)
    return f"{saved} {changed}".strip()


def recovery_question(game: BaseGame) -> NeedsConfirmation | None:
    """On opening the page, offer back the game an earlier run closed without saving."""
    if not game.recovery_available():
        return None
    decline = recovery_decline(opened=bool(game.path))
    restore = [Answer("Restore", Flag.CONFIRM)]
    return NeedsConfirmation(RECOVERY_QUESTION, "restore", restore, cancel=decline)


def new_character(game: Game, form: SheetForm) -> str:
    if not form.ticked(Flag.CONFIRM) and game.has_unsaved_state():
        raise NeedsConfirmation(NEW_CHARACTER_QUESTION, "new-character", REPLACE)
    return game.new_character()


def save(game: BaseGame, form: SheetForm) -> str:
    try:
        return game.save(overwrite=form.ticked(Flag.OVERWRITE))
    except FileExistsError as error:
        question = replace_question("save", error.filename)
        raise NeedsConfirmation(question, "save", OVERWRITE) from error


def load(game: BaseGame, form: SheetForm) -> str:
    saved, path = game.read_save(form.text("session-path"))
    if game.has_unsaved_state() and not form.ticked(Flag.CONFIRM):
        raise NeedsConfirmation(load_question(saved.name), "load", REPLACE)
    return game.load(saved, path)


def upload(game: BaseGame, form: SheetForm) -> str:
    text = form.text("session-file")
    saved = game.read_save_text(text)
    if game.has_unsaved_state() and not form.ticked(Flag.CONFIRM):
        question = load_question(saved.name)
        raise NeedsConfirmation(question, "upload", REPLACE, carry={"session-file": text})
    return game.load(saved, None)


def export(game: BaseGame, form: SheetForm) -> str:
    try:
        return game.export_history(form.text("export-path"), overwrite=form.ticked(Flag.OVERWRITE))
    except FileExistsError as error:
        question = replace_question("file", error.filename)
        raise NeedsConfirmation(question, "export", OVERWRITE) from error


SESSION_ACTIONS: dict[str, Callable[[BaseGame, SheetForm], str]] = {
    "undo": lambda game, form: game.undo(),
    "roll-d6": lambda game, form: game.roll_one_die(),
    "restore": lambda game, form: game.restore_recovery(),
    # Shows the sheet again with the fields taken in, for changes such as Scared or the notes
    # preview that alter what the sheet shows without being a game action.
    "update": lambda game, form: "",
    "save": save,
    "load": load,
    "upload": upload,
    "export": export,
}

ACTIONS: dict[str, Callable[[Game, SheetForm], str]] = {
    **SESSION_ACTIONS,
    "start-game": lambda game, form: game.start_game(tuple(form.numbers("rank"))),
    "roll": lambda game, form: game.roll(form.get("attribute")),
    "reroll": lambda game, form: game.reroll(set(form.numbers("reroll"))),
    "apply-bonus": lambda game, form: game.apply_bonus(BonusKind(form.text("kind")), form.number("die")),
    "apply-tech": lambda game, form: game.apply_tech(form.number("index"), form.number("die")),
    "strain-box": lambda game, form: game.set_strain_box(form.number("index"), form.ticked("marked")),
    "take-strain": lambda game, form: game.take_strain(),
    "take-wound": lambda game, form: game.take_wound(),
    "second-wind": lambda game, form: game.second_wind(),
    "new-scenario": lambda game, form: game.start_scenario(),
    "sacrifice-tech": lambda game, form: game.sacrifice_tech(form.number("index")),
    "resources": lambda game, form: game.adjust_resources(form.number("amount")),
    "spend-resources": lambda game, form: game.spend_resources(ResourceEffect(form.text("effect"))),
    "lose-crafted-item": lambda game, form: game.lose_crafted_item(),
    "sacrifice-item": lambda game, form: game.sacrifice_item(BonusKind(form.text("kind"))),
    "build-barricade": lambda game, form: game.spend_on_barricade(form.number("barricade-spend"), build=True),
    "strengthen-barricade": lambda game, form: game.spend_on_barricade(
        form.number("barricade-spend"), build=False
    ),
    "gain-corruption": lambda game, form: game.gain_corruption(form.number("corruption-amount")),
    "avoid-strain": lambda game, form: game.avoid_strain(form.number("corruption-amount")),
    "recover": lambda game, form: game.recover_after(Difficulty(form.text("recovery-difficulty"))),
    "add-manifestation": lambda game, form: game.change_manifestations(add=True),
    "remove-manifestation": lambda game, form: game.change_manifestations(add=False),
    "recover-wound": lambda game, form: game.recover_wound(),
    "wound-recovered": lambda game, form: game.set_wound_recovered(form.ticked("marked")),
    "standing": lambda game, form: game.set_standing(form.number("standing")),
    "new-character": new_character,
    "change-kit": change_kit,
}


def slot_field(slot: TypedSlot) -> str:
    """The form field for a slot of ``Scenario.typed``, such as ``scenario-danger-0-name``."""
    return "-".join(("scenario", *map(str, slot)))


def scenario_danger_kind(form: SheetForm, prefix: str) -> tuple[DangerClass, Difficulty, Standing | None]:
    standing = form.get(f"{prefix}-standing")
    return (
        DangerClass(form.text(f"{prefix}-class")),
        Difficulty(form.text(f"{prefix}-difficulty")),
        Standing(standing) if standing else None,
    )


def change_scenario_danger(game: GmGame, form: SheetForm) -> str:
    index = form.number("index")
    kind = scenario_danger_kind(form, f"scenario-kind-{index}")
    return game.change_scenario_danger(index, *kind)


def roll_on(game: GmGame, form: SheetForm) -> str:
    kind = form.text("roll-on")
    return game.roll_on(Slot.INCITEMENT if kind == Slot.INCITEMENT else ScenarioList(kind))


def upload_scenario(game: GmGame, form: SheetForm) -> str:
    """A sheet of several scenarios asks which, carrying the file's text to the answer."""
    text = form.text("scenario-file")
    try:
        return game.import_scenario(text, form.number_or("scenario-choice", None))
    except ChooseScenario as asked:
        answers = [Answer(title, "scenario-choice", str(index)) for index, title in enumerate(asked.titles)]
        raise NeedsConfirmation(
            SCENARIO_CHOICE_QUESTION, "upload-scenario", answers, carry={"scenario-file": text}
        ) from None


def collect_gm(game: GmGame, form: SheetForm) -> None:
    """Copy the GM page's fields into the game: the session text, the scene's notes, the
    Dangers' names and the scenario."""
    if not form.has_sheet:
        return
    collect_session(game, form)
    form.take("scene-notes", game.type_scene_notes)
    take_numbered(form, "danger-name", len(game.scene.dangers), game.rename_danger)
    typed = {slot: form.get(slot_field(slot)) for slot in game.scenario.typed()}
    game.type_into_scenario({slot: text for slot, text in typed.items() if text is not None})


GM_ACTIONS: dict[str, Callable[[GmGame, SheetForm], str]] = {
    **SESSION_ACTIONS,
    "set-pcs": lambda game, form: game.set_pc_count(form.number("pcs")),
    "add-danger": lambda game, form: game.add_danger(
        form.text("new-danger-name"),
        DangerClass(form.text("danger-class")),
        Difficulty(form.text("difficulty")),
        Standing(form.text("standing")) if form.get("standing") else None,
    ),
    "remove-danger": lambda game, form: game.remove_danger(form.number("index")),
    "add-scenario-danger": lambda game, form: game.add_scenario_danger(
        form.text("new-scenario-danger-name"), *scenario_danger_kind(form, "new-scenario-danger")
    ),
    "change-scenario-danger": change_scenario_danger,
    "remove-scenario-danger": lambda game, form: game.remove_scenario_danger(form.number("index")),
    "clear-scenario": lambda game, form: game.clear_scenario(),
    "start-scene": lambda game, form: game.start_scene(form.number("scenario-scene")),
    "end-scene": lambda game, form: game.end_scene(),
    "lose-scene": lambda game, form: game.lose_scene(),
    "roll-on": roll_on,
    "upload-scenario": upload_scenario,
    "commit-hits": lambda game, form: game.commit_hits(form.number("amount")),
    "raise-threshold": lambda game, form: game.raise_threshold(form.number("amount")),
    "acting": lambda game, form: game.choose_acting(form.number_or("acting", None)),
    "hostile": lambda game, form: game.set_hostile(form.ticked("hostile")),
    "activate": lambda game, form: game.activate(),
    "clash": lambda game, form: game.clash(),
    "task-strain": lambda game, form: game.task_strain(
        Complexity(form.text("task")), form.number_or("mismatched", 0)
    ),
    "barricade": lambda game, form: game.move_barricade(form.number("step")),
    "hits-spent": lambda game, form: game.spend_hits(form.number("amount")),
    "task-done": lambda game, form: game.task_done(Complexity(form.text("task"))),
    "set-revelations": lambda game, form: game.set_revelations(form.number("revelations")),
    "change-kit": change_gm_kit,
}

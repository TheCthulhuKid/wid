from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from random import Random
from typing import Any, ClassVar

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import (
    Button,
    Checkbox,
    DataTable,
    Input,
    Select,
    Static,
    TabbedContent,
    TabPane,
    TextArea,
)

from wid.dangers import BARRICADE_MAX, DANGERS_MAX, DangerClass, Difficulty, classes_for
from wid.formatting import (
    GM_KIT_QUESTION,
    NO_ACTIVATION_HINT,
    SCENARIO_CHOICE_QUESTION,
    activation_line,
    barricade_text,
    class_reference_rows,
    danger_summary,
    danger_title,
    difficulty_reference_rows,
    loadout_heading,
    loadout_rows,
    revelations_line,
    scenario_danger_text,
    scene_summary,
)
from wid.gm import GmGame
from wid.profiles import Genre
from wid.rolls import Standing
from wid.scenario import (
    DANGER_TEXTS,
    ENTRIES,
    INCITEMENTS,
    SCENARIO_DANGERS_MAX,
    SCENARIO_TEXTS,
    Scenario,
    ScenarioList,
    Slot,
    TypedSlot,
)
from wid.scenario_sheet import ChooseScenario
from wid.ui.base import ButtonTables, PaletteCommand
from wid.ui.dialogs import CANCEL, Answer, Choice
from wid.ui.sessions import SessionActions
from wid.ui.widgets import (
    STRONGEST,
    ActivationGroup,
    DangerName,
    GameRow,
    NotesGroup,
    RemoveDangerButton,
    RemoveScenarioDangerButton,
    ScenarioDangerSelect,
    ScenarioGroup,
    SceneGroup,
    SessionFile,
    SessionName,
)

KEEP_SCENE = "keep-scene"
START_NEW = "start-new"
# The selects that give a scenario Danger its kind, as their ids name them, and the field of
# the Danger each one sets.
KIND_FIELDS = {"class": "danger_class", "difficulty": "difficulty", "standing": "standing"}

# Buttons that run one game action and show what it says.
GAME_BUTTONS: dict[str, Callable[[GmGame], str]] = {
    "undo": GmGame.undo,
    "clear-scenario": GmGame.clear_scenario,
    "end-scene": GmGame.end_scene,
    "lose-scene": GmGame.lose_scene,
    "roll-d6": GmGame.roll_one_die,
    "activate": GmGame.activate,
    "clash": GmGame.clash,
    "barricade-up": lambda game: game.move_barricade(1),
    "barricade-down": lambda game: game.move_barricade(-1),
}

# The answers to the kit question that change the kit.
KIT_CHANGES: dict[str, Callable[[GmGame, Genre], str]] = {
    KEEP_SCENE: GmGame.keep_scene,
    START_NEW: GmGame.start_new,
}


def text_of(field: Input | TextArea) -> str:
    return field.text if isinstance(field, TextArea) else field.value


def set_text(field: Input | TextArea, text: str) -> None:
    if isinstance(field, TextArea):
        field.load_text(text)
    else:
        field.value = text


class GmApp(SessionActions[GmGame]):
    """The GM's terminal screen: the scenario and the scene, with the activations on the right."""

    OTHER_SCREEN = "the player's screen"
    KIT_QUESTION = GM_KIT_QUESTION
    KIT_ANSWERS = (
        Answer(KEEP_SCENE, "Keep scene", "warning"),
        Answer(START_NEW, "Start new", "warning"),
        Answer(CANCEL, "Cancel"),
    )
    BINDINGS: ClassVar = [
        ("d", "change_theme", "Theme"),
        ("a", "show_tab('scenario')", "Scenario"),
        ("e", "show_tab('scene')", "Scene"),
        ("s", "show_tab('session')", "Session"),
        ("g", "switch_role", "Player"),
        ("ctrl+r", "activate", "Activate"),
        ("ctrl+l", "toggle_history", "Log"),
    ]

    def make_game(self, rng: Random | None, recovery_path: Path | None) -> GmGame:
        return GmGame(rng=rng, recovery_path=recovery_path)

    @property
    def genre(self) -> Genre:
        return self.game.genre

    def compose_configuration(self) -> ComposeResult:
        yield GameRow(start=False, id="profile-fields")
        with TabbedContent(id="details", initial="tab-scene"):
            with TabPane("Scenario", id="tab-scenario"):
                yield ScenarioGroup(id="scenario")
            with TabPane("Scene", id="tab-scene"):
                yield SceneGroup(id="scene")
            with TabPane("Session", id="tab-session"):
                yield SessionName()
                yield NotesGroup()
                yield SessionFile(new_character=False)

    def compose_output(self) -> ComposeResult:
        with Horizontal(id="actions"):
            yield Button("Show log", id="toggle-history")
            yield Button("Activate Danger", id="activate", variant="primary")
            yield Button("Roll 1d6", id="roll-d6", tooltip="Roll one die outside an activation")
            yield Button("Undo", id="undo", disabled=True, tooltip="Take back the last change")
        yield Static(id="feedback", markup=False)
        yield ActivationGroup()

    def action_activate(self) -> None:
        self.act(self.game.activate)

    def collect(self) -> None:
        game = self.game
        self.collect_session()
        game.type_scene_notes(self.query_one("#scene-notes", TextArea).text)
        game.type_into_scenario({slot: text_of(field) for slot, field in self.scenario_fields()})

    def scenario_fields(self) -> Iterator[tuple[TypedSlot, Input | TextArea]]:
        """Each box the GM types the scenario into, with its slot in ``Scenario.typed``."""
        for field in SCENARIO_TEXTS:
            yield (Slot.TEXT, field), self.text_box(f"#scenario-{field}")
        for kind in ScenarioList:
            for index in range(ENTRIES):
                yield (kind.value, index), self.query_one(f"#{kind.value}-{index}", Input)
        for row in range(INCITEMENTS):
            yield (Slot.INCITEMENT, row), self.query_one(f"#incitement-{row}", Input)
        for index, danger in enumerate(self.game.scenario.dangers):
            for text in DANGER_TEXTS:
                yield (
                    (Slot.DANGER, danger.id, text),
                    self.text_box(f"#scenario-danger-{text}-{index}"),
                )

    def text_box(self, selector: str) -> Input | TextArea:
        box = self.query_one(selector)
        if not isinstance(box, Input | TextArea):
            raise TypeError(f"{selector} is not a text box.")
        return box

    def refresh_sheet(self) -> None:
        # Undo can bring the kit back with the scene.
        if self.chosen("#genre") != self.genre:
            self.show_genre()
            self.show_classes()
        self.show_scene()
        self.show_acting()
        self.show_scenario()
        self.show_scene_start()
        self.show_scene_buttons()
        self.update_trackers()
        self.show_activation()
        self.show_reference()
        self.finish_refresh()

    def show_scene(self) -> None:
        """The PCs, a row for each Danger, the summary and the scene notes."""
        scene = self.game.scene
        with self.prevent(Select.Changed, Checkbox.Changed, Input.Changed):
            self.query_one("#pc-count", Select).value = scene.pc_count
            self.query_one("#hostile", Checkbox).value = scene.hostile
            for index in range(DANGERS_MAX):
                shown = index < len(scene.dangers)
                self.query_one(f"#danger-row-{index}").display = shown
                if not shown:
                    continue
                danger = scene.dangers[index]
                summary = danger_summary(danger, index, scene.pc_count)
                self.query_one(f"#danger-summary-{index}", Static).update(summary)
                self.query_one(f"#danger-name-{index}", Input).value = danger.name
        self.query_one("#scene-summary", Static).update(scene_summary(scene))
        notes = self.query_one("#scene-notes", TextArea)
        if notes.text != scene.notes:
            notes.load_text(scene.notes)

    def show_acting(self) -> None:
        """Offer the strongest or one of the Dangers, once there is more than one to choose."""
        scene = self.game.scene
        self.query_one("#acting-row").display = len(scene.dangers) > 1
        selector = self.query_one("#acting", Select)
        titles = [(danger_title(danger, index), index) for index, danger in enumerate(scene.dangers)]
        with self.prevent(Select.Changed):
            selector.set_options([("Strongest", STRONGEST), *titles])
            selector.value = self.acting_choice

    def show_scene_buttons(self) -> None:
        """Enable the scene's buttons that have something to act on."""
        scene = self.game.scene
        self.query_one("#end-scene", Button).disabled = not scene.overcome
        self.query_one("#lose-scene", Button).disabled = not scene.dangers or scene.overcome
        self.query_one("#add-danger", Button).disabled = len(scene.dangers) >= DANGERS_MAX
        for button_id in ("commit-hits", "raise-threshold", "activate"):
            self.query_one(f"#{button_id}", Button).disabled = not scene.dangers
        self.query_one("#clash", Button).disabled = not (scene.dangers and scene.hostile)

    def show_activation(self) -> None:
        """The last activation, and the loadout and text of the Danger that acts."""
        scene = self.game.scene
        activation = self.game.last_activation
        self.query_one("#activation", Static).update(
            activation_line(activation) if activation else NO_ACTIVATION_HINT
        )
        self.query_one("#loadout-heading", Static).update(loadout_heading(scene))
        table = self.query_one("#loadout", DataTable)
        table.clear()
        table.add_rows(loadout_rows(scene.loadout, self.genre))
        danger_text = scenario_danger_text(self.game.scene_from_scenario)
        self.query_one("#scene-danger-text", Static).update(danger_text)

    def show_scene_start(self) -> None:
        """Offer the scenario's Dangers to start a scene with, once the last scene has ended.
        While a scene runs, the choice moves on to the next Danger; between scenes, the GM's
        own choice stays."""
        dangers = self.game.scenario.dangers
        self.query_one("#start-scene-row").display = bool(dangers)
        selector = self.query_one("#scenario-scene", Select)
        if dangers:
            chosen = selector.value
            keep = not self.game.scene.dangers and chosen in range(len(dangers))
            with self.prevent(Select.Changed):
                selector.set_options(
                    [(danger_title(danger, index), index) for index, danger in enumerate(dangers)]
                )
                selector.value = chosen if keep else self.game.next_scenario_index
        start = self.query_one("#start-scene", Button)
        start.disabled = bool(self.game.scene.dangers) or selector.is_blank()

    def show_scenario(self) -> None:
        scenario, profile = self.game.scenario, self.profile
        typed = scenario.typed()
        with self.prevent(Select.Changed, Input.Changed, TextArea.Changed):
            for slot, field in self.scenario_fields():
                if text_of(field) != typed[slot]:
                    set_text(field, typed[slot])
            for index in range(SCENARIO_DANGERS_MAX):
                shown = index < len(scenario.dangers)
                self.query_one(f"#scenario-danger-row-{index}").display = shown
                if not shown:
                    continue
                danger = scenario.dangers[index]
                summary = danger_summary(danger, index, self.game.scene.pc_count)
                self.query_one(f"#scenario-danger-summary-{index}", Static).update(summary)
                for part, name in KIND_FIELDS.items():
                    value = getattr(danger, name)
                    self.query_one(f"#scenario-danger-{part}-{index}", Select).value = (
                        Select.NULL if value is None else value
                    )
        for row in self.query("#scenario .standing-field"):
            row.display = profile.has_standing
        full = len(scenario.dangers) >= SCENARIO_DANGERS_MAX
        self.query_one("#add-scenario-danger", Button).disabled = full
        self.query_one("#clear-scenario", Button).disabled = scenario == Scenario()

    def show_reference(self) -> None:
        """The kit's classes, and the difficulties for the scene's PCs."""
        for table_id, rows in (
            ("#class-reference", class_reference_rows(self.genre)),
            ("#difficulty-reference", difficulty_reference_rows(self.game.scene.pc_count)),
        ):
            table = self.query_one(table_id, DataTable)
            table.clear()
            table.add_rows(rows)

    def update_trackers(self) -> None:
        """Show the kit's trackers only: a Danger's standing, the barricade, the revelations."""
        profile, scene = self.profile, self.game.scene
        self.query_one("#standing-row").display = profile.has_standing
        self.query_one("#mismatched-row").display = profile.has_standing
        self.query_one("#barricade-row").display = profile.has_barricade
        self.query_one("#barricade", Static).update(barricade_text(scene.barricade))
        self.query_one("#barricade-up", Button).disabled = scene.barricade >= BARRICADE_MAX
        self.query_one("#barricade-down", Button).disabled = scene.barricade == 0
        self.query_one("#revelations-field").display = profile.has_revelations
        self.query_one("#revelations", Static).update(revelations_line(scene))
        with self.prevent(Select.Changed):
            self.query_one("#revelation-count", Select).value = scene.revelations
        done = scene.revelation_progress >= scene.revelation_total
        for button_id in ("hits-spent", "task-done"):
            self.query_one(f"#{button_id}", Button).disabled = done

    def show_game(self) -> None:
        game = self.game
        with self.prevent(Input.Changed, Select.Changed):
            self.query_one("#session-name", Input).value = game.name
            self.query_one("#session-path", Input).value = game.path
            self.query_one("#genre", Select).value = game.genre
            self.show_classes()
        self.query_one("#session-notes", TextArea).load_text(game.notes)
        self.sub_title = game.name
        self.clear_log()
        self.refresh_sheet()

    def show_classes(self) -> None:
        """Offer the base classes and the kit's; a new Danger's choice starts over at the first."""
        classes = classes_for(self.genre)
        options = [(kind.label, kind) for kind in classes]
        with self.prevent(Select.Changed):
            for selector in self.query("#danger-class, #new-scenario-danger-class").results(Select):
                selector.set_options(options)
                selector.value = classes[0]
            for selector in self.query(ScenarioDangerSelect):
                if selector.part == "class":
                    selector.set_options(options)

    def change_kit(self, genre: Genre, answer: str) -> str | None:
        change = KIT_CHANGES.get(answer)
        return None if change is None else change(self.game, genre)

    def add_danger(self) -> None:
        name_field = self.query_one("#new-danger-name", Input)
        name = name_field.value
        kind = self.chosen_kind("#danger-class", "#difficulty", "#danger-standing")
        if self.act(lambda: self.game.add_danger(name, *kind)):
            name_field.value = ""

    def add_scenario_danger(self) -> None:
        name_field = self.query_one("#new-scenario-danger-name", Input)
        name = name_field.value
        kind = self.chosen_kind(*(f"#new-scenario-danger-{part}" for part in KIND_FIELDS))
        if self.act(lambda: self.game.add_scenario_danger(name, *kind)):
            name_field.value = ""

    def chosen_kind(
        self, class_id: str, difficulty_id: str, standing_id: str
    ) -> tuple[DangerClass, Difficulty, Standing | None]:
        """The class, difficulty and standing chosen in three selects. A kit without standing
        gives none."""
        standing = self.chosen(standing_id) if self.profile.has_standing else None
        return self.chosen(class_id), self.chosen(difficulty_id), standing

    def import_scenario(self, choice: int | None = None) -> None:
        """Import from the Scenario file; a file of several asks which first."""
        path = self.query_one("#scenario-path", Input).value
        try:
            self.act(lambda: self.game.import_scenario_file(path, choice))
        except ChooseScenario as asked:
            answers = [Answer(f"scenario-{index}", title) for index, title in enumerate(asked.titles)]
            self.push_screen(
                Choice(SCENARIO_CHOICE_QUESTION, [*answers, Answer(CANCEL, "Cancel")]),
                self.finish_import,
            )

    def finish_import(self, answer: str | None) -> None:
        if answer is None or answer == CANCEL:
            self.feedback("Import cancelled; the scenario is unchanged.")
            return
        self.import_scenario(int(answer.removeprefix("scenario-")))

    def export_scenario(self) -> None:
        path = self.query_one("#scenario-path", Input).value
        self.write_asking_first(
            lambda overwrite: self.game.export_scenario(path, overwrite=overwrite), "file", "Export"
        )

    def act_on_chosen(self, selector: str, action: Callable[[GmGame, Any], str]) -> None:
        """Run a game action with what the select ``selector`` holds."""
        chosen = self.chosen(selector)
        self.act(lambda: action(self.game, chosen))

    def task_strain(self) -> None:
        complexity = self.chosen("#task")
        mismatched = self.chosen("#mismatched") if self.profile.has_standing else 0
        self.act(lambda: self.game.task_strain(complexity, mismatched))

    def select_changed(self, event: Select.Changed) -> None:
        select = event.select
        handler = SELECTS.get(select.id or "") or SELECTS.get(type(select))
        if handler is not None:
            handler(self, select)

    def choose(self, select: Select, held: object, action: Callable[[GmGame, Any], str]) -> None:
        """Run ``action`` with the select's value, unless the game already holds it.

        Textual announces every select once when it mounts, and that is no choice of the GM's."""
        value = select.selection
        if value != held:
            self.act(lambda: action(self.game, value))

    @property
    def acting_choice(self) -> int:
        """What the Acting Danger select shows for the Danger the game rolls on."""
        scene = self.game.scene
        index = scene.acting_index
        return STRONGEST if scene.acting is None or index is None else index

    def choose_acting(self, select: Select) -> None:
        self.choose(
            select,
            self.acting_choice,
            lambda game, value: game.choose_acting(None if value == STRONGEST else value),
        )

    def change_scenario_danger(self, select: ScenarioDangerSelect) -> None:
        index, dangers = select.index, self.game.scenario.dangers
        # An empty row's select announces itself too.
        if index >= len(dangers):
            return
        held = getattr(dangers[index], KIND_FIELDS[select.part])
        kind = self.chosen_kind(*(f"#scenario-danger-{part}-{index}" for part in KIND_FIELDS))
        self.choose(select, held, lambda game, _: game.change_scenario_danger(index, *kind))

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        if event.checkbox.id == "hostile" and event.value == event.checkbox.value:
            hostile = event.value
            self.act(lambda: self.game.set_hostile(hostile))

    def on_input_changed(self, event: Input.Changed) -> None:
        field = event.input
        if isinstance(field, DangerName) and event.value == field.value:
            self.game.rename_danger(field.index, event.value)

    def button_tables(self) -> ButtonTables["GmApp", GmGame]:
        return TYPED_BUTTONS, GAME_BUTTONS, APP_BUTTONS

    def palette_commands(self) -> Sequence[PaletteCommand["GmApp"]]:
        return PALETTE_COMMANDS


# The tables below name GmApp's methods, so they follow the class.

# Selects by id, or else by type, and what changing one does.
SELECTS: dict[str | type[Select], Callable[[GmApp, Any], object]] = {
    "pc-count": lambda app, select: app.choose(select, app.game.scene.pc_count, GmGame.set_pc_count),
    "revelation-count": lambda app, select: app.choose(
        select, app.game.scene.revelations, GmGame.set_revelations
    ),
    "scenario-scene": lambda app, select: app.show_scene_start(),
    "acting": GmApp.choose_acting,
    ScenarioDangerSelect: GmApp.change_scenario_danger,
}

TYPED_BUTTONS: dict[type[Button], Callable[[GmApp, Any], object]] = {
    RemoveDangerButton: lambda app, button: app.act(lambda: app.game.remove_danger(button.index)),
    RemoveScenarioDangerButton: lambda app, button: app.act(
        lambda: app.game.remove_scenario_danger(button.index)
    ),
}

PALETTE_COMMANDS: tuple[PaletteCommand[GmApp], ...] = (
    ("Save session", "Save the game to the session file", GmApp.action_save_session),
    ("Load session", "Open a saved session", GmApp.action_load_session),
    (
        "Export history",
        "Write the scene, notes and history to a Markdown file",
        GmApp.action_export_history,
    ),
    ("Activate Danger", "Roll the Danger's ability, target and attribute", GmApp.action_activate),
    ("Undo", "Take back the last change to the scene", lambda app: app.act(app.game.undo)),
    (
        "Switch to player",
        "Show the player's screen; the scene stays as it is",
        GmApp.action_switch_role,
    ),
)

APP_BUTTONS: dict[str, Callable[[GmApp], object]] = {
    "save-session": GmApp.action_save_session,
    "export-history": GmApp.action_export_history,
    "load-session": GmApp.action_load_session,
    "toggle-history": GmApp.action_toggle_history,
    "add-danger": GmApp.add_danger,
    "add-scenario-danger": GmApp.add_scenario_danger,
    "start-scene": lambda app: app.act_on_chosen("#scenario-scene", GmGame.start_scene),
    "import-scenario": GmApp.import_scenario,
    "export-scenario": GmApp.export_scenario,
    "roll-on": lambda app: app.act_on_chosen("#roll-on-list", GmGame.roll_on),
    "commit-hits": lambda app: app.act_on_chosen("#amount", GmGame.commit_hits),
    "raise-threshold": lambda app: app.act_on_chosen("#amount", GmGame.raise_threshold),
    "task-strain": GmApp.task_strain,
    "hits-spent": lambda app: app.act_on_chosen("#amount", GmGame.spend_hits),
    "task-done": lambda app: app.act_on_chosen("#task", GmGame.task_done),
}

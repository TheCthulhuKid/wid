from collections.abc import Sequence
from itertools import pairwise
from typing import ClassVar

from textual import events, on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Grid, Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    DataTable,
    Input,
    Label,
    Markdown,
    RichLog,
    Select,
    Static,
    TextArea,
)

from wid.dangers import (
    DANGERS_MAX,
    PC_MAX,
    PC_MIN,
    PC_START,
    REVELATIONS_DEFAULT,
    REVELATIONS_MAX,
    Complexity,
    DangerClass,
    Difficulty,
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
    NO_DANGER_HINT,
    NO_RESULT_HINT,
    POWER_LABELS,
    RANKS_HINT,
    REFERENCE_DICE,
    ROLL_ON_LABELS,
    SCENARIO_LIST_LABELS,
    THRESHOLD_AMOUNTS,
    strain_box_name,
)
from wid.profiles import PROFILES, Genre
from wid.rolls import (
    MANIFESTATION_LIMIT,
    OLDHEART_MAX_POOL,
    POWERS,
    RANK_MAX,
    RANKS,
    RESOURCES_MAX,
    SCARED_MAX,
    SECOND_WIND_STRAIN,
    STANDING_LABELS,
    STANDING_START,
    STRAIN_ENDINGS,
    BonusKind,
    PowerMode,
    Standing,
    StrainTracker,
    Word,
    standing_label,
)
from wid.scenario import ENTRIES, SCENARIO_DANGERS_MAX
from wid.sessions import NAME_MAX


class AttributeRollButton(Button):
    """Rolls the attribute at ``index`` in the current kit."""

    def __init__(self, index: int, **kwargs):
        super().__init__("Roll", id=f"roll-attribute-{index}", **kwargs)
        self.index = index


class BonusButton(Button):
    """Applies the named bonus ``kind`` to the current test."""

    def __init__(self, label: str, kind: BonusKind, **kwargs):
        super().__init__(label, id=f"apply-{kind}", **kwargs)
        self.kind = kind


class PowerName(Input):
    """Text box naming the Heckboy power at ``index`` of ``POWERS``."""

    def __init__(self, index: int, **kwargs):
        mode = POWERS[index].value.capitalize()
        super().__init__(placeholder=f"{mode} power name", id=f"power-name-{index}", **kwargs)
        self.index = index


class PowerToggle(Checkbox):
    """Uses the power ``mode`` in the next roll; at most one is ticked."""

    def __init__(self, mode: PowerMode, **kwargs):
        super().__init__("Use", id=f"use-{mode}", **kwargs)
        self.mode = mode


class BonusName(Input):
    """Text box naming the bonus ``kind``."""

    def __init__(self, kind: BonusKind, **kwargs):
        super().__init__(id=f"name-{kind}", **kwargs)
        self.kind = kind


class TechName(Input):
    """Text box naming the Tech piece at ``index``."""

    def __init__(self, index: int, **kwargs):
        super().__init__(placeholder="Empty: name it when you use it", id=f"tech-name-{index}", **kwargs)
        self.index = index


class TechUseButton(Button):
    """Adds the Tech piece at ``index`` to the chosen die of the current test."""

    def __init__(self, index: int, **kwargs):
        super().__init__("Use", id=f"use-tech-{index}", variant="primary", **kwargs)
        self.index = index


class ManifestationName(Input):
    """Optional name of the Oldheart manifestation at ``index``."""

    def __init__(self, index: int, **kwargs):
        super().__init__(
            placeholder=f"Manifestation {index + 1}",
            id=f"manifestation-name-{index}",
            disabled=True,
            **kwargs,
        )
        self.index = index


class SacrificeItemButton(Button):
    """Gives up the item ``kind`` for Resources, in This Isn't Happening."""

    def __init__(self, kind: BonusKind, **kwargs):
        super().__init__(
            "Sacrifice", id=f"sacrifice-{kind}", tooltip="Give the item up for Resources", **kwargs
        )
        self.kind = kind


class SacrificeButton(Button):
    """Drops the Tech piece at ``index`` to 0 strength."""

    def __init__(self, index: int, **kwargs):
        super().__init__(
            "Sacrifice",
            id=f"sacrifice-tech-{index}",
            tooltip="Drop this piece to 0 to stop an extermination",
            **kwargs,
        )
        self.index = index


# Muscle sets the number of Tech slots, so there is one per rank.
TECH_SLOTS = RANK_MAX


class StrainBox(Checkbox):
    """One of the twelve strain boxes."""

    def __init__(self, index: int, label: str = "", *, tooltip: str, **kwargs):
        super().__init__(label, id=f"strain-box-{index}", tooltip=tooltip, **kwargs)
        self.index = index
        self.description = tooltip

    def sync(self, tracker: StrainTracker) -> None:
        """Show the tracker's state; boxes that cannot change are disabled and say why."""
        self.value = tracker.boxes[self.index]
        note = tracker.lock_reason(self.index)
        self.disabled = note is not None
        self.tooltip = note or self.description


class StrainName(Input):
    """Name of the wound or defeat on strain ``row``."""

    def __init__(self, row: int, **kwargs):
        super().__init__(id=f"strain-name-{row}", **kwargs)
        self.row = row


class RerollDie(Checkbox):
    """Selects die ``index`` for an Oldheart reroll."""

    def __init__(self, index: int, **kwargs):
        super().__init__(f"Reroll die {index + 1}", id=f"reroll-die-{index}", **kwargs)
        self.index = index


class GameRow(Horizontal):
    """Genre kit selector beside the Load button and, for a player, the Start button."""

    def __init__(self, *, start: bool = True, **kwargs):
        super().__init__(**kwargs)
        self.start = start

    def compose(self) -> ComposeResult:
        with Vertical(classes="field"):
            yield Label("Genre kit")
            yield Select(
                [(profile.name, genre) for genre, profile in PROFILES.items()],
                value=Genre.CORE,
                allow_blank=False,
                id="genre",
            )
        with Horizontal(id="game-controls"):
            if self.start:
                yield Button("Start game", id="start-game", variant="primary")
            yield Button("Load session", id="load-session")


class CharacterGroup(Grid):
    def compose(self) -> ComposeResult:
        for field, label in CHARACTER_LABELS.items():
            with Vertical(classes="field"):
                yield Label(label)
                yield Input(placeholder=label, id=f"character-{field}")


class AttributeSetup(Vertical):
    def compose(self) -> ComposeResult:
        yield Label(RANKS_HINT, id="attribute-instructions")
        with Vertical(id="attribute-ranks"):
            # One row per rank, as each attribute takes a different one.
            for index in range(RANK_MAX):
                with Horizontal(classes="attribute-row", id=f"attribute-row-{index}"):
                    yield Label(id=f"attribute-label-{index}")
                    yield Select(
                        [(str(rank), rank) for rank in RANKS],
                        value=index + 1,
                        allow_blank=False,
                        id=f"attribute-rank-{index}",
                    )
                    yield AttributeRollButton(index, variant="primary", disabled=True)


class NotesGroup(Vertical):
    def compose(self) -> ComposeResult:
        yield Label("Session notes (Markdown)")
        with Horizontal(id="notes-toolbar"):
            yield Button("Preview", id="toggle-notes-preview")
            yield Button("Bold", id="notes-bold")
            yield Button("Italic", id="notes-italic")
            yield Button("Heading", id="notes-heading")
        yield TextArea(placeholder="Character and campaign notes", id="session-notes")
        with VerticalScroll(id="notes-preview-panel"):
            yield Markdown(open_links=False, id="notes-preview")

    @on(Button.Pressed, "#toggle-notes-preview")
    async def toggle_preview(self, event: Button.Pressed) -> None:
        event.stop()
        editor = self.query_one(TextArea)
        preview = self.query_one("#notes-preview-panel")
        showing_preview = not preview.display
        if showing_preview:
            await self.query_one(Markdown).update(editor.text)
        editor.display = not showing_preview
        preview.display = showing_preview
        event.button.label = "Edit" if showing_preview else "Preview"
        for button in self.query("#notes-toolbar Button").exclude("#toggle-notes-preview"):
            button.disabled = showing_preview
        if not showing_preview:
            editor.focus()

    @on(TextArea.Changed, "#session-notes")
    async def refresh_preview(self) -> None:
        if self.query_one("#notes-preview-panel").display:
            await self.query_one(Markdown).update(self.query_one(TextArea).text)

    @on(Button.Pressed, "#notes-bold, #notes-italic, #notes-heading")
    def format_notes(self, event: Button.Pressed) -> None:
        event.stop()
        editor = self.query_one(TextArea)
        start, end = sorted(editor.selection)
        if event.button.id == "notes-heading":
            last_row = end[0] - 1 if end[0] > start[0] and end[1] == 0 else end[0]
            start = (start[0], 0)
            end = (last_row, len(editor.document.get_line(last_row)))
            text = editor.get_text_range(start, end)
            replacement = "\n".join(f"# {line}" for line in text.split("\n"))
        else:
            marker, placeholder = {
                "notes-bold": ("**", "bold text"),
                "notes-italic": ("*", "italic text"),
            }[event.button.id or ""]
            replacement = f"{marker}{editor.selected_text or placeholder}{marker}"
        editor.replace(replacement, start, end, maintain_selection_offset=False)
        editor.focus()


class SessionName(Vertical):
    def compose(self) -> ComposeResult:
        yield Label("Session name")
        yield Input(placeholder="Name this session", max_length=NAME_MAX, id="session-name")


class SessionFile(Vertical):
    """The file path with Save and Export and, for a player, New character."""

    def __init__(self, *, new_character: bool = True, **kwargs):
        super().__init__(**kwargs)
        self.new_character = new_character

    def compose(self) -> ComposeResult:
        yield Label("Session file (JSON)")
        yield Input(placeholder="/path/to/session.json", id="session-path")
        with Horizontal(classes="button-row"):
            yield Button("Save session", id="save-session", variant="primary")
            yield Button("Export history", id="export-history")
            if self.new_character:
                yield Button("New character", id="new-character")


class HistoryPanel(Vertical):
    """The action history, shown and hidden with Show log; both apps have one."""

    def compose(self) -> ComposeResult:
        yield Label("Action history")
        yield Static(id="history-statistics", markup=False)
        yield RichLog(id="log", wrap=True, markup=False)


class RollOptions(Horizontal):
    """Scared, assisted and expertise for the next test."""

    def compose(self) -> ComposeResult:
        with Vertical(id="fear-field", classes="field"):
            yield Label("Scared")
            yield Select([(str(n), n) for n in range(SCARED_MAX + 1)], value=0, allow_blank=False, id="fear")
        with Vertical(classes="field", id="assisted-field"):
            yield Label("Assisted")
            yield Checkbox(id="assisted", tooltip="Assisted: +1 die; hits on 4+")
        with Vertical(classes="field", id="expertise-field"):
            yield Label("Expertise")
            with Horizontal(id="expertise-controls"):
                yield Checkbox(id="expertise", tooltip="Include expertise: +1 hit")
                yield BonusName(BonusKind.EXPERTISE, placeholder="Describe expertise")
                yield BonusButton("+1 hit", BonusKind.EXPERTISE, variant="primary", disabled=True)


DOTS = range(len(STANDING_LABELS))


class StandingTrack(Widget, can_focus=True):
    """Ball Season's five-dot Standing track; click a dot, or press ← and →, to ask to move it."""

    BINDINGS: ClassVar = [
        Binding("left", "move(-1)", "Move toward Esteemed", show=False),
        Binding("right", "move(1)", "Move toward Scandalous", show=False),
    ]
    standing = reactive(STANDING_START)

    class Moved(Message):
        """The player asked for ``standing``; the app decides whether it is allowed."""

        def __init__(self, standing: int):
            super().__init__()
            self.standing = standing

    def on_mount(self) -> None:
        self.tooltip = "Click a dot, or press ← and →"

    def render(self) -> str:
        dots = " ".join("●" if index == self.standing else "○" for index in DOTS)
        return f"{dots}  {standing_label(self.standing)}"

    def action_move(self, step: int) -> None:
        self.post_message(self.Moved(self.standing + step))

    def on_click(self, event: events.Click) -> None:
        # Each dot is followed by a space, so a dot and its gap share two cells.
        dot = event.x // 2
        if dot in DOTS:
            self.post_message(self.Moved(dot))


class KitControls(Vertical):
    """Kit-specific controls, and the resulting pool size."""

    def compose(self) -> ComposeResult:
        # Ball Season: a one-test option, on its own row so the options row keeps its width.
        with Horizontal(id="target-standing-row"):
            yield Label("Target standing")
            yield Select(
                [(standing.label, standing) for standing in Standing],
                prompt="No standing",
                id="target-standing",
                tooltip="The tier the test is made against: each tier apart is 1 more hit to pass",
            )
        with Vertical(id="resource-field", classes="field"):
            yield Label("Resources")
            with Horizontal(id="resource-row"):
                yield Button("−", id="resources-down", tooltip="Take 1 from Resources")
                yield Static(id="resource-count")
                yield Button("+", id="resources-up", tooltip="Add 1 to Resources")
                yield Button(f"Spend {RESOURCES_MAX} Resources", id="spend-resources", variant="primary")
            yield Label("Resources to spend")
            with Horizontal(id="barricade-spend-row"):
                yield Select(
                    [(str(spent), spent) for spent in BARRICADE_SPENDS],
                    value=1,
                    allow_blank=False,
                    id="barricade-spend",
                )
                yield Button("Build barricade", id="build-barricade")
                yield Button("Strengthen barricade", id="strengthen-barricade")
        with Vertical(id="corruption-field", classes="field"):
            yield Label(id="corruption-status")
            with Horizontal(id="corruption-row"):
                yield Select(
                    [(str(amount), amount) for amount in CORRUPTION_AMOUNTS],
                    value=1,
                    allow_blank=False,
                    id="corruption-amount",
                    tooltip="Corruption gained at once, such as from a Danger or avoided strain",
                )
                yield Button("Gain Corruption", id="gain-corruption", variant="primary")
                yield Button(
                    "Avoid strain",
                    id="avoid-strain",
                    tooltip="Strain avoided on a task costs as much Corruption",
                )
            for index in range(MANIFESTATION_LIMIT):
                yield ManifestationName(index)
            with Horizontal(classes="button-row"):
                yield Button("Add manifestation", id="add-manifestation")
                yield Button("Remove manifestation", id="remove-manifestation")
            with Horizontal(classes="button-row"):
                yield Button(
                    "Recover wound",
                    id="recover-wound",
                    tooltip="Once per scenario, with a manifestation",
                )
                yield Checkbox(
                    "Wound recovered",
                    id="wound-recovered",
                    tooltip="Untick it when a new scenario starts",
                )
        with Vertical(id="standing-field", classes="field"):
            yield Label("Standing")
            yield StandingTrack(id="standing")
        with Vertical(id="powers"):
            for index, mode in enumerate(POWERS):
                with Horizontal(classes="named-bonus"):
                    with Vertical(classes="field"):
                        yield Label(POWER_LABELS[mode])
                        yield PowerName(index)
                    yield PowerToggle(mode)
        with Horizontal(id="recovery-row"):
            with Vertical(classes="field", id="recovery-field"):
                yield Label("Danger")
                yield Select(
                    [(difficulty.label, difficulty) for difficulty in Difficulty],
                    value=Difficulty.HEAVY,
                    allow_blank=False,
                    id="recovery-difficulty",
                    tooltip="The difficulty of the Danger just overcome",
                )
            yield Button("Recover", id="recover", tooltip="Recovery after a Danger, by the kit")
        yield Static(id="pool")


# The Apply to die choice before there is a roll; the others are the dice's indices.
NO_DIE = -1
NO_DIE_OPTION = ("Roll first", NO_DIE)


class ItemsGroup(Vertical):
    """The target die, then the named items or, in a kit with Tech, the Tech slots."""

    def compose(self) -> ComposeResult:
        with Horizontal(id="item-target-row"):
            yield Label("Apply to die")
            yield Select([NO_DIE_OPTION], value=NO_DIE, allow_blank=False, id="item-target")
        with Vertical(id="item-rows"):
            for kind in (BonusKind.APPROPRIATE_ITEM, BonusKind.INAPPROPRIATE_ITEM):
                label = BONUS_LABELS[kind]
                with Horizontal(classes="named-bonus"):
                    with Vertical(classes="field"):
                        yield Label(label)
                        yield BonusName(kind, placeholder=f"{label} name")
                    yield BonusButton("+1 value", kind, variant="primary", disabled=True)
                    yield SacrificeItemButton(kind)
            with Horizontal(classes="named-bonus", id="crafted-row"):
                with Vertical(classes="field"):
                    yield Label(BONUS_LABELS[BonusKind.CRAFTED_ITEM])
                    yield BonusName(
                        BonusKind.CRAFTED_ITEM,
                        placeholder=f"Spend {RESOURCES_MAX} Resources to craft",
                        disabled=True,
                    )
                yield BonusButton("+1 value", BonusKind.CRAFTED_ITEM, variant="primary", disabled=True)
                yield SacrificeItemButton(BonusKind.CRAFTED_ITEM)
                yield Button("Lose", id="lose-crafted-item", disabled=True)
        with Vertical(id="tech-controls"):
            for index in range(TECH_SLOTS):
                with Horizontal(classes="named-bonus", id=f"tech-row-{index}"):
                    with Vertical(classes="field"):
                        yield Label(id=f"tech-label-{index}")
                        yield TechName(index)
                    yield TechUseButton(index, disabled=True)
                    yield SacrificeButton(index)
            with Horizontal(id="tech-scenario-row"):
                yield Static(id="tech-attributes")
                yield Button("New scenario", id="new-scenario")


class StrainGroup(Vertical):
    def compose(self) -> ComposeResult:
        with Horizontal(classes="button-row"):
            yield Button("Take 1 strain", id="take-strain", variant="primary")
            yield Button("Take 1 wound", id="take-wound", variant="primary")
            yield Button(
                "Second Wind",
                id="second-wind",
                tooltip=f"Clear {SECOND_WIND_STRAIN} strain, once",
            )
        # A row runs from the box after the last ending to its own.
        for row, (before, ending) in enumerate(pairwise((-1, *STRAIN_ENDINGS))):
            name = strain_box_name(ending)
            with Horizontal(classes="strain-row"):
                with Horizontal(classes="strain-checks"):
                    for column, index in enumerate(range(before + 1, ending + 1)):
                        ends_row = index == ending
                        description = name if ends_row else f"strain {column + 1}"
                        yield StrainBox(
                            index,
                            name if ends_row else "",
                            classes="strain-ending" if ends_row else "strain-box",
                            tooltip=f"Row {row + 1}: {description}",
                        )
                yield StrainName(row, placeholder=f"{name} name")
        yield Static(id="strain-status", markup=False)


class RollerGroup(VerticalScroll):
    def compose(self) -> ComposeResult:
        yield Static(id="tested-attribute", markup=False)
        yield Static(NO_RESULT_HINT, id="dice", markup=False)
        yield Static(id="summary")
        yield Static(id="resources")
        with Horizontal(classes="button-row"):
            yield Button("Undo", id="undo", disabled=True, tooltip="Take back the last change")
            yield Button("Copy result", id="copy-result", disabled=True, tooltip="Copy the dice as text")
        with Vertical(id="reroll-controls"):
            yield Label("Oldheart: select dice from the current test")
            for index in range(OLDHEART_MAX_POOL):
                yield RerollDie(index)
            yield Button("Reroll selected", id="reroll-button", disabled=True)


class DangerName(Input):
    """Text box naming the Danger at ``index`` of the scene."""

    def __init__(self, index: int, **kwargs):
        super().__init__(placeholder=f"Danger {index + 1}", id=f"danger-name-{index}", **kwargs)
        self.index = index


class RemoveDangerButton(Button):
    """Takes the Danger at ``index`` out of the scene."""

    def __init__(self, index: int, **kwargs):
        super().__init__("Remove", id=f"remove-danger-{index}", **kwargs)
        self.index = index


# The Acting Danger choice for the strongest; the others are the Dangers' indices.
STRONGEST = -1


def new_danger_fields() -> ComposeResult:
    """The name, class, difficulty and standing of a Danger to add to the scene."""
    with Horizontal(id="new-danger"):
        with Vertical(classes="field"):
            yield Label("Name")
            yield Input(placeholder="Optional", id="new-danger-name")
        with Vertical(classes="field", id="class-field"):
            yield Label("Class")
            yield Select(
                [(kind.label, kind) for kind in DangerClass],
                value=DangerClass.BRUTE,
                allow_blank=False,
                id="danger-class",
            )
        with Vertical(classes="field", id="difficulty-field"):
            yield Label("Difficulty")
            yield Select(
                [(difficulty.label, difficulty) for difficulty in Difficulty],
                value=Difficulty.HEAVY,
                allow_blank=False,
                id="difficulty",
            )
        yield Button("Add Danger", id="add-danger", variant="primary")
    # Ball Season: the standing of the Danger being added, on its own row so the add row
    # still fits 80 columns.
    with Horizontal(id="standing-row"):
        yield Label("Standing")
        yield Select(
            [(standing.label, standing) for standing in Standing],
            value=Standing.REPUTABLE,
            allow_blank=False,
            id="danger-standing",
        )


def danger_rows() -> ComposeResult:
    """A row for each Danger of the scene, then the choice of which one acts."""
    with Vertical(id="danger-rows"):
        for index in range(DANGERS_MAX):
            with Vertical(classes="danger-row", id=f"danger-row-{index}"):
                yield Static(id=f"danger-summary-{index}", markup=False)
                with Horizontal(classes="danger-controls"):
                    yield DangerName(index)
                    yield RemoveDangerButton(index)
    with Horizontal(id="acting-row"):
        yield Label("Acting Danger")
        yield Select([("Strongest", STRONGEST)], value=STRONGEST, allow_blank=False, id="acting")


def threshold_and_task_rows() -> ComposeResult:
    """The hits against the threshold, the clash between Dangers and a task's strain."""
    with Horizontal(id="threshold-row"):
        with Vertical(classes="field", id="amount-field"):
            yield Label("Amount")
            yield Select(
                [(str(amount), amount) for amount in THRESHOLD_AMOUNTS],
                value=1,
                allow_blank=False,
                id="amount",
            )
        yield Button("Commit hits", id="commit-hits", variant="primary")
        yield Button("Raise threshold", id="raise-threshold")
    with Horizontal(id="hostile-row"):
        yield Checkbox("Dangers fight each other", id="hostile")
        yield Button("Dangers clash", id="clash", tooltip="End of round: 1d6 off the threshold")
    with Horizontal(id="task-row"):
        with Vertical(classes="field", id="task-field"):
            yield Label("Task")
            yield Select(
                [(complexity.label, complexity) for complexity in Complexity],
                value=Complexity.LOW,
                allow_blank=False,
                id="task",
            )
        yield Button("Task strain", id="task-strain", tooltip="Log the strain a task taxes")
    # Ball Season: the PCs whose standing differs from the task's, 1 strain each.
    with Horizontal(id="mismatched-row"):
        yield Label("PCs of another standing")
        yield Select(
            [(str(count), count) for count in range(PC_MAX + 1)],
            value=0,
            allow_blank=False,
            id="mismatched",
        )


def kit_trackers() -> ComposeResult:
    """The barricade and the revelations, each shown in its own kit only."""
    with Horizontal(id="barricade-row"):
        yield Static(id="barricade", markup=False)
        yield Button("Barricade +1", id="barricade-up")
        yield Button("Barricade −1", id="barricade-down")
    with Vertical(id="revelations-field"):
        yield Static(id="revelations", markup=False)
        with Horizontal(id="revelations-row"):
            with Vertical(classes="field", id="revelation-count-field"):
                yield Label("Revelations")
                yield Select(
                    [(str(count), count) for count in range(1, REVELATIONS_MAX + 1)],
                    value=REVELATIONS_DEFAULT,
                    allow_blank=False,
                    id="revelation-count",
                )
            yield Button("Hits spent", id="hits-spent", tooltip="Advance by the Amount")
            yield Button("Task done", id="task-done", tooltip="Advance by the Task's complexity")


class SceneGroup(Vertical):
    """The GM's scene: the PCs, the Dangers, the threshold and whether the Dangers clash."""

    def compose(self) -> ComposeResult:
        with Horizontal(id="pc-row"):
            yield Label("PCs")
            yield Select(
                [(str(count), count) for count in range(PC_MIN, PC_MAX + 1)],
                value=PC_START,
                allow_blank=False,
                id="pc-count",
            )
        # Shown once the scenario has a Danger to start a scene with.
        with Horizontal(id="start-scene-row"):
            yield Select([], prompt="Scenario Danger", id="scenario-scene")
            yield Button("Start scene", id="start-scene", variant="primary")
        yield from new_danger_fields()
        yield from danger_rows()
        yield Static(NO_DANGER_HINT, id="scene-summary", markup=False)
        with Horizontal(id="scene-end-row"):
            yield Button("End scene", id="end-scene", tooltip="Once the scene is overcome")
            yield Button("They're dead. They're all dead!", id="lose-scene", variant="error")
        yield from threshold_and_task_rows()
        yield from kit_trackers()
        with Horizontal(id="roll-on-row"):
            yield Label("Roll on")
            yield Select(
                [(label, kind) for kind, label in ROLL_ON_LABELS.items()],
                allow_blank=False,
                id="roll-on-list",
            )
            yield Button("Roll", id="roll-on", tooltip="Roll 1d6 on the scenario")
        yield Label("Scene notes")
        yield TextArea(id="scene-notes", classes="short-text")
        with Collapsible(title="Danger reference", collapsed=True, id="reference-section"):
            yield Static(REFERENCE_DICE, id="reference-dice", markup=False)
            yield DataTable(id="class-reference", cursor_type="none", zebra_stripes=True)
            yield DataTable(id="difficulty-reference", cursor_type="none", zebra_stripes=True)

    def on_mount(self) -> None:
        self.query_one("#class-reference", DataTable).add_columns(*CLASS_REFERENCE_COLUMNS)
        self.query_one("#difficulty-reference", DataTable).add_columns(*DIFFICULTY_REFERENCE_COLUMNS)


class ScenarioDangerSelect(Select):
    """The class, difficulty or standing of the scenario Danger at ``index``. A sheet can leave
    the standing out, so that one can be blank."""

    def __init__(
        self, index: int, part: str, options: Sequence[tuple[str, Word]], value: Word, **kwargs
    ) -> None:
        super().__init__(
            options,
            value=value,
            allow_blank=part == "standing",
            prompt="No standing",
            id=f"scenario-danger-{part}-{index}",
            **kwargs,
        )
        self.index = index
        self.part = part


class RemoveScenarioDangerButton(Button):
    def __init__(self, index: int, **kwargs):
        super().__init__("Remove", id=f"remove-scenario-danger-{index}", **kwargs)
        self.index = index


def kind_selects(index: int | None = None) -> ComposeResult:
    """Class, Difficulty and Standing for the scenario Danger at ``index``, or a new one."""
    parts = (
        ("Class", "class", [(kind.label, kind) for kind in DangerClass], DangerClass.BRUTE),
        ("Difficulty", "difficulty", [(each.label, each) for each in Difficulty], Difficulty.HEAVY),
        ("Standing", "standing", [(each.label, each) for each in Standing], Standing.REPUTABLE),
    )
    for label, part, options, value in parts:
        with Vertical(classes=f"field {part}-field"):
            yield Label(label)
            if index is None:
                yield Select(options, value=value, allow_blank=False, id=f"new-scenario-danger-{part}")
            else:
                yield ScenarioDangerSelect(index, part, options, value)


class ScenarioGroup(Vertical):
    """The GM's scenario sheet: its text, lists, incitement and Dangers, then its notes."""

    def compose(self) -> ComposeResult:
        yield Label("Scenario file (Markdown)")
        yield Input(placeholder="/path/to/scenario.md", id="scenario-path")
        with Horizontal(classes="button-row"):
            yield Button("Import scenario", id="import-scenario")
            yield Button("Export scenario", id="export-scenario")
        for field, label in (("title", "Title"), ("author", "Author"), ("themes", "Themes")):
            with Vertical(classes="field"):
                yield Label(label)
                yield Input(id=f"scenario-{field}")
        for field, label in (("pitch", "Pitch"), ("cast", "Cast")):
            yield Label(label)
            yield TextArea(id=f"scenario-{field}", classes="short-text")
        for kind, title in SCENARIO_LIST_LABELS.items():
            with Collapsible(title=title, collapsed=True, id=f"{kind.value}-section"):
                for index in range(ENTRIES):
                    yield Input(placeholder=str(index + 1), id=f"{kind.value}-{index}")
        with Collapsible(title="Incitement", collapsed=True, id="incitement-section"):
            for row, roll in enumerate(INCITEMENT_ROLLS):
                yield Input(placeholder=roll, id=f"incitement-{row}")
        with Vertical(id="scenario-dangers"):
            for index in range(SCENARIO_DANGERS_MAX):
                with Vertical(classes="danger-row", id=f"scenario-danger-row-{index}"):
                    yield Static(id=f"scenario-danger-summary-{index}", markup=False)
                    with Horizontal(classes="danger-controls"):
                        yield Input(placeholder=f"Danger {index + 1}", id=f"scenario-danger-name-{index}")
                        yield RemoveScenarioDangerButton(index)
                    with Horizontal(classes="scenario-danger-kind"):
                        yield from kind_selects(index)
                    yield TextArea(
                        placeholder="Description",
                        id=f"scenario-danger-description-{index}",
                        classes="short-text",
                    )
                    yield TextArea(
                        placeholder="Notes",
                        id=f"scenario-danger-notes-{index}",
                        classes="short-text",
                    )
        with Horizontal(id="new-scenario-danger"):
            with Vertical(classes="field"):
                yield Label("Name")
                yield Input(placeholder="Optional", id="new-scenario-danger-name")
            yield from kind_selects()
        with Horizontal(id="scenario-buttons"):
            yield Button("Add scenario Danger", id="add-scenario-danger", variant="primary")
            yield Button("Clear scenario", id="clear-scenario", variant="warning")
        yield Label("Scenario notes")
        yield TextArea(id="scenario-notes", classes="short-text")


class ActivationGroup(VerticalScroll):
    """The last activation and the loadout table of the Danger that acts."""

    def compose(self) -> ComposeResult:
        yield Static(NO_ACTIVATION_HINT, id="activation", markup=False)
        yield Static(id="loadout-heading", markup=False)
        yield DataTable(id="loadout", cursor_type="none", zebra_stripes=True)
        yield Static(id="scene-danger-text", markup=False)

    def on_mount(self) -> None:
        self.query_one(DataTable).add_columns(*LOADOUT_COLUMNS)

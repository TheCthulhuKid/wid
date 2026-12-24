"""What the player's and the GM's terminal screens share: the theme and settings, the feedback
line, running a game action, the history log, the kit question, the command palette, and the
save, load, export and quit dialogs."""

from abc import abstractmethod
from collections.abc import Callable, Iterable, Sequence
from functools import partial
from pathlib import Path
from random import Random
from typing import Any, ClassVar, Literal

from textual import on
from textual.app import App, ComposeResult, SystemCommand
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.events import Resize
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    RichLog,
    Select,
    Static,
    TabbedContent,
    TextArea,
)
from textual.widgets.tabbed_content import ContentTabs

from wid.base_game import BaseGame, player_message
from wid.formatting import (
    RECOVERY_QUESTION,
    load_question,
    quit_question,
    recovery_decline,
    replace_question,
)
from wid.history import HistoryEntry, history_statistics
from wid.profiles import Genre, WiDProfile
from wid.sessions import SaveFile
from wid.settings import load_settings, save_settings
from wid.ui.dialogs import (
    SAVE_FIRST,
    Answer,
    Choice,
    ConfirmQuit,
    ConfirmSessionAction,
    ExportHistory,
    LoadGame,
)
from wid.ui.themes import DANGER_THEME, danger_theme
from wid.ui.widgets import HistoryPanel

# Below these sizes the panel switches to one-row controls and starts with sections collapsed.
SHORT_HEIGHT = 30
SMALL_WIDTH = 100
# Below these widths the layout tightens, then the footer shortens its key list.
COMPACT_WIDTH = 112
COMPACT_FOOTER_WIDTH = 90

# What an app exits with to ask for the other role
SWITCH = "switch"

type PaletteCommand[A] = tuple[str, str, Callable[[A], object]]
# Any: a handler takes its own button type, which a dict's type can't say
type ButtonTables[A, G] = tuple[
    dict[type[Button], Callable[[A, Any], object]],
    dict[str, Callable[[G], str]],
    dict[str, Callable[[A], object]],
]


class BaseApp[G: BaseGame[Any, Any]](App):
    """A terminal front end: widgets that show a game and pass the actions to it.

    Each app composes its own panels, copies what was typed into its game (``collect``), redraws
    from it (``refresh_sheet`` and ``show_game``), and names its button tables, its palette
    commands and the answers of its kit question.

    Saving, loading, exporting and quitting are the same for both. The game does that work, and
    the methods here only ask the player to confirm and show the outcome.
    """

    CSS_PATH = "roller.tcss"
    TITLE = "We're in Danger"
    OTHER_SCREEN: ClassVar[str]
    KIT_QUESTION: ClassVar[str]
    TYPING_PAUSE: ClassVar[float] = 3.0
    KIT_ANSWERS: ClassVar[tuple[Answer, ...]]

    def __init__(
        self,
        *,
        rng: Random | None = None,
        settings_path: Path | None = None,
        recovery_path: Path | None = None,
        open_path: str | None = None,
        game: G | None = None,
    ):
        if open_path is not None and game is not None:
            raise ValueError("A path or a game may be given, not both")
        super().__init__()
        self.settings_path = settings_path
        self.settings = load_settings(settings_path)
        self.coloured_genre = Genre.CORE
        self.register_theme(danger_theme(self.coloured_genre))
        self.layout: dict[str, object] = {}
        self.resumed = game is not None
        self.game = game if game is not None else self.make_game(rng, recovery_path)
        self.open_path = open_path
        self.logged = 0
        self.pending_genre: Genre | None = None
        self.typing: Timer | None = None
        self.other_game: BaseGame[Any, Any] | None = None

    @abstractmethod
    def make_game(self, rng: Random | None, recovery_path: Path | None) -> G: ...

    @property
    @abstractmethod
    def genre(self) -> Genre:
        """The game's current kit."""

    @property
    def profile(self) -> WiDProfile:
        return self.game.profile

    @abstractmethod
    def compose_configuration(self) -> ComposeResult:
        """The left panel's widgets."""

    @abstractmethod
    def compose_output(self) -> ComposeResult:
        """The right panel's widgets."""

    @abstractmethod
    def collect(self) -> None:
        """Copy what the player typed, ticked or chose into the game before it acts."""

    def collect_session(self) -> None:
        """Copy the Session tab's name, file and notes, the same for both roles."""
        self.game.name = self.query_one("#session-name", Input).value
        self.game.path = self.query_one("#session-path", Input).value
        self.game.notes = self.query_one("#session-notes", TextArea).text

    @abstractmethod
    def refresh_sheet(self) -> None:
        """Bring every control up to date with the game; every change ends here."""

    @abstractmethod
    def show_game(self) -> None:
        """Show a game that was replaced (loaded, a new kit), text fields included."""

    @abstractmethod
    def change_kit(self, genre: Genre, answer: str) -> str | None:
        """Change the kit as the kit question's ``answer`` asks; None keeps the current kit."""

    @abstractmethod
    def button_tables(self) -> ButtonTables[Any, G]: ...

    @abstractmethod
    def palette_commands(self) -> Sequence[PaletteCommand[Any]]: ...

    @property
    def history(self) -> list[HistoryEntry]:
        return self.game.history

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="workspace"):
            with VerticalScroll(id="configuration"):
                yield from self.compose_configuration()
            with Vertical(id="output"):
                yield from self.compose_output()
        yield HistoryPanel(id="history-panel")
        yield Footer()

    def on_mount(self) -> None:
        self.restore_theme()
        self.set_short_mode(self.size.height < SHORT_HEIGHT)
        self.restore_layout()
        if self.resumed:
            self.show_game()
            return
        self.refresh_sheet()
        if self.open_path:
            message = self.game.open_file(self.open_path)
            self.show_game()
            self.feedback(message)
        self.offer_recovery()

    def on_resize(self, event: Resize) -> None:
        self.set_class(event.size.width < COMPACT_WIDTH, "compact")
        self.query_one(Footer).compact = event.size.width < COMPACT_FOOTER_WIDTH
        self.set_short_mode(event.size.height < SHORT_HEIGHT)

    def set_short_mode(self, short: bool) -> None:
        """In a short terminal, use one-row controls so more of the panel fits."""
        self.set_class(short, "short")
        panel = self.query_one("#configuration").query("Button, Input, Select, Checkbox")
        controls = [*panel.exclude(".strain-box, .strain-ending"), *self.query("#output .button-row Button")]
        for control in controls:
            # The four widget types each define ``compact``, with no shared base.
            control.compact = short  # type: ignore[attr-defined]

    def restore_layout(self) -> None:
        """Apply the remembered layout, where an app has one."""

    def restore_theme(self) -> None:
        self.theme = self.settings.theme if self.settings.theme in self.available_themes else DANGER_THEME
        self.watch(self, "theme", self.remember_theme, init=False)
        self.watch(self, "theme", self.redraw_for_theme, init=False)

    def redraw_for_theme(self) -> None:
        """Redraw what is coloured by the theme, where an app has such a thing."""

    def remember_theme(self, theme: str) -> None:
        self.save_settings_change(theme=theme)

    def save_settings_change(self, **changes: object) -> None:
        self.settings = self.settings.model_copy(update=changes)
        try:
            save_settings(self.settings, self.settings_path)
        except OSError as error:
            self.feedback(f"Could not save settings: {player_message(error)}")

    def collect_typed(self) -> bool:
        """Copy what was typed into the game and the recovery copy, without redrawing.

        False when the text was refused."""
        try:
            self.collect()
        except ValueError as error:
            self.feedback(player_message(error))
            return False
        if warning := self.game.keep_recovery():
            self.feedback(warning)
        return True

    @property
    def busy(self) -> bool:
        """Whether a question is open, which hides the screen's fields from ``collect``."""
        return self.pending_genre is not None or len(self.screen_stack) > 1

    def action_switch_role(self) -> None:
        if self.busy:
            return
        if self.collect_typed():
            self.exit(SWITCH)

    def feedback(self, message: str) -> None:
        self.query_one("#feedback", Static).update(message)

    def chosen(self, selector: str) -> Any:
        """The value of the select ``selector``, or None when it is blank."""
        return self.query_one(selector, Select).selection

    def act(self, action: Callable[[], str]) -> bool:
        """Run a game action, show its message or why it was refused, and refresh the screen.

        Nothing runs while the kit-change dialog is open, since the game may be about to go.
        """
        if self.pending_genre is not None:
            return False
        self.collect()
        try:
            message = action()
        except ValueError as error:
            self.feedback(player_message(error))
            self.refresh_sheet()
            return False
        self.feedback(message)
        self.refresh_sheet()
        return True

    @on(Input.Changed)
    @on(TextArea.Changed)
    def wait_for_a_pause(self) -> None:
        if self.typing is not None:
            self.typing.stop()
        self.typing = self.set_timer(self.TYPING_PAUSE, self.keep_typed)

    def keep_typed(self) -> None:
        self.typing = None
        if not self.is_running:
            return
        if self.busy:
            self.wait_for_a_pause()
            return
        self.collect_typed()

    def finish_refresh(self) -> None:
        """The end of every ``refresh_sheet``: the kit's colours, the log, Undo and the recovery
        copy."""
        self.show_kit_colours()
        self.write_new_history()
        self.query_one("#undo", Button).disabled = not self.game.can_undo
        if warning := self.game.keep_recovery():
            self.feedback(warning)

    def show_kit_colours(self) -> None:
        """Give the danger theme the kit's highlight once the kit changed (new, loaded, undone)."""
        if self.genre == self.coloured_genre:
            return
        self.coloured_genre = self.genre
        self.register_theme(danger_theme(self.genre))
        if self.theme == DANGER_THEME:
            self.refresh_css(animate=False)

    def write_new_history(self) -> None:
        """Add the entries the log does not show yet; ``show_game`` clears it for a new game."""
        log = self.query_one("#log", RichLog)
        for entry in self.history[self.logged :]:
            log.write(str(entry))
        self.logged = len(self.history)
        statistics = self.query_one("#history-statistics", Static)
        statistics.update(history_statistics(self.history))

    def clear_log(self) -> None:
        self.query_one("#log", RichLog).clear()
        self.logged = 0

    def action_show_tab(self, name: str) -> None:
        tabs = self.query_one("#details", TabbedContent)
        tabs.active = f"tab-{name}"
        # Focus the tab bar, not a field: letters typed in a field would swallow the shortcuts.
        tabs.query_one(ContentTabs).focus()

    def action_toggle_history(self) -> None:
        panel = self.query_one("#history-panel")
        toggle = self.query_one("#toggle-history", Button)
        if panel.display and self.query_one("#log").has_focus:
            toggle.focus()
        panel.display = not panel.display
        toggle.label = "Hide log" if panel.display else "Show log"

    def action_change_theme(self) -> None:
        self.search_themes()

    def request_genre(self, genre: Genre, *, offer_save: bool = True) -> None:
        """The kit selector changed: ask what to do with the game when it has unsaved changes.

        **Save first** saves, then asks again without that answer.
        """
        if genre == self.genre or self.pending_genre is not None:
            return
        self.pending_genre = genre
        self.collect()
        if not self.game.has_unsaved_state():
            self.finish_genre_change(self.KIT_ANSWERS[0].id)
            return
        answers = (SAVE_FIRST, *self.KIT_ANSWERS) if offer_save else self.KIT_ANSWERS
        self.push_screen(Choice(self.KIT_QUESTION, answers), self.finish_genre_change)

    def finish_genre_change(self, answer: str | None) -> None:
        genre = self.pending_genre
        self.pending_genre = None
        if genre is None:
            return
        if answer == SAVE_FIRST.id:
            self.show_genre()
            self.action_save_session(then=lambda: self.request_genre(genre, offer_save=False))
            return
        message = None if answer is None else self.change_kit(genre, answer)
        if message is None:
            self.show_genre()
            return
        self.show_game()
        self.feedback(message)

    def show_genre(self) -> None:
        with self.prevent(Select.Changed):
            self.query_one("#genre", Select).value = self.genre

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.value != event.select.value:
            return
        if event.select.id == "genre":
            self.request_genre(self.chosen("#genre"))
        else:
            self.select_changed(event)

    def select_changed(self, event: Select.Changed) -> None:
        """A selector other than the kit changed, where an app acts on one."""

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button = event.button
        typed_buttons, game_buttons, app_buttons = self.button_tables()
        if (typed := typed_buttons.get(type(button))) is not None:
            typed(self, button)
        elif (action := game_buttons.get(button.id or "")) is not None:
            self.act(lambda: action(self.game))
        elif (handler := app_buttons.get(button.id or "")) is not None:
            handler(self)

    def get_system_commands(self, screen: Screen) -> Iterable[SystemCommand]:
        """The command palette (Ctrl+P): Textual's own commands, then the game's main actions.

        The game's actions are left out over a dialog, so none runs behind it or asks a second
        question on top of it.
        """
        yield from super().get_system_commands(screen)
        if screen is not self.screen_stack[0]:
            return
        for title, help_text, handler in self.palette_commands():
            yield SystemCommand(title, help_text, partial(handler, self))

    def write_asking_first(
        self,
        write: Callable[[bool], str],
        kind: Literal["save", "file"],
        what: str,
        then: Callable[[], None] | None = None,
        *,
        overwrite: bool = False,
    ) -> None:
        """Write a file with ``write(overwrite)``. One that would replace a file is asked about
        first, and written again on a yes. ``then`` runs once the file is written."""
        try:
            done = self.act(lambda: write(overwrite))
        except FileExistsError as error:

            def answered(confirmed: bool | None) -> None:
                if confirmed:
                    self.write_asking_first(write, kind, what, then, overwrite=True)
                else:
                    self.feedback(f"{what} cancelled; existing file unchanged.")

            self.push_screen(ConfirmSessionAction(replace_question(kind, error.filename)), answered)
            return
        if done and then is not None:
            then()

    def action_save_session(self, then: Callable[[], None] | None = None) -> None:
        """Save; ``then`` runs once the save is done, after any question about replacing."""

        def saved() -> None:
            self.query_one("#session-name", Input).value = self.game.name
            self.sub_title = self.game.name
            if then is not None:
                then()

        self.write_asking_first(lambda overwrite: self.game.save(overwrite=overwrite), "save", "Save", saved)

    def action_export_history(self) -> None:
        if self.pending_genre is not None:
            return
        self.collect()
        try:
            self.game.require_history()
        except ValueError as error:
            self.feedback(player_message(error))
            return
        self.push_screen(ExportHistory(self.game.default_export_path()), self.export_history_path)

    def export_history_path(self, value: str | None) -> None:
        if value is None:
            return
        self.write_asking_first(
            lambda overwrite: self.game.export_history(value, overwrite=overwrite), "file", "Export"
        )

    async def action_quit(self) -> None:
        """Ctrl+Q, which asks first when quitting would lose unsaved changes."""
        # Pressed again while the question is open, it would stack a second copy.
        if isinstance(self.screen, ConfirmQuit):
            return
        # An open dialog covers the fields, and the action that opened it took them already.
        if self.screen is self.screen_stack[0]:
            self.collect()
        here = self.game.has_unsaved_state()
        there = self.other_game is not None and self.other_game.has_unsaved_state()
        if not here and not there:
            self.exit()
            return
        question = quit_question(here, self.OTHER_SCREEN if there else "")
        self.push_screen(ConfirmQuit(question, "Quit"), self.finish_quit)

    def finish_quit(self, confirmed: bool | None) -> None:
        if confirmed:
            self.game.discard_recovery()
            if self.other_game is not None:
                self.other_game.discard_recovery()
            self.exit()
        else:
            self.feedback("Quit cancelled; the game is still open.")

    def offer_recovery(self) -> None:
        """On start, offer back the game an earlier run closed without saving."""
        if self.game.recovery_available():
            decline = recovery_decline(opened=bool(self.game.path))
            question = ConfirmSessionAction(RECOVERY_QUESTION, "Restore", decline)
            self.push_screen(question, self.finish_recovery)

    def finish_recovery(self, confirmed: bool | None) -> None:
        if not confirmed:
            return
        try:
            message = self.game.restore_recovery()
        except ValueError as error:
            self.feedback(player_message(error))
            return
        self.show_game()
        self.feedback(message)

    def action_load_session(self) -> None:
        if self.pending_genre is not None:
            return
        self.collect()
        self.push_screen(LoadGame(self.game.path), self.load_session_path)

    def load_session_path(self, value: str | None) -> None:
        if value is None:
            return
        try:
            saved, path = self.game.read_save(value)
        except ValueError as error:
            self.feedback(player_message(error))
            return
        if self.game.has_unsaved_state():
            self.push_screen(
                ConfirmSessionAction(load_question(saved.name)),
                lambda confirmed: self.finish_load(saved, path, confirmed),
            )
        else:
            self.finish_load(saved, path, True)

    def finish_load(self, saved: SaveFile, path: Path, confirmed: bool) -> None:
        if not confirmed:
            self.feedback("Load cancelled; current game unchanged.")
            return
        message = self.game.load(saved, path)
        self.show_game()
        self.feedback(message)

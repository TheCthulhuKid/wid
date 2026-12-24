from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from textual.widgets import Input

from wid.base_game import BaseGame, player_message
from wid.formatting import (
    RECOVERY_QUESTION,
    load_question,
    quit_question,
    recovery_decline,
    replace_question,
)
from wid.sessions import SaveFile
from wid.ui.base import BaseApp
from wid.ui.dialogs import ConfirmQuit, ConfirmSessionAction, ExportHistory, LoadGame


class SessionActions[G: BaseGame[Any, Any]](BaseApp[G]):
    """The save, load, export and quit dialogs both terminal apps share.

    The game does the work; these methods only ask the player to confirm and show the outcome.
    """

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
            for game in self.open_games():
                game.discard_recovery()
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

    def open_games(self) -> list[BaseGame[Any, Any]]:
        """This app's game, and the one waiting on the other screen, if any."""
        games: list[BaseGame[Any, Any]] = [self.game]
        if self.other_game is not None:
            games.append(self.other_game)
        return games

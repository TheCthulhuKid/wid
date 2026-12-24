import pytest
from helpers import click, run_app
from textual.document._document import Selection
from textual.widgets import Markdown, TextArea

pytestmark = pytest.mark.ui


def test_bold_wraps_the_selection():
    async def scenario(app, pilot):
        editor = app.query_one("#session-notes", TextArea)
        editor.load_text("A clue")
        editor.selection = Selection((0, 2), (0, 6))
        await click(app, pilot, "#notes-bold")
        assert editor.text == "A **clue**"

    run_app(scenario)


def test_heading_marks_the_line():
    async def scenario(app, pilot):
        editor = app.query_one("#session-notes", TextArea)
        editor.load_text("A clue")
        await click(app, pilot, "#notes-heading")
        assert editor.text == "# A clue"

    run_app(scenario)


def test_the_preview_shows_the_notes_and_keeps_the_source():
    notes = "# Campaign 🎲\n\n**Danger** and *hope*\n\n- Keep the map"

    async def scenario(app, pilot):
        editor = app.query_one("#session-notes", TextArea)
        preview = app.query_one("#notes-preview", Markdown)
        editor.load_text(notes)
        await click(app, pilot, "#toggle-notes-preview")
        assert not editor.display
        assert preview.source == notes
        assert preview.query("MarkdownH1")
        await click(app, pilot, "#toggle-notes-preview")
        assert editor.display
        assert editor.text == notes

    run_app(scenario)

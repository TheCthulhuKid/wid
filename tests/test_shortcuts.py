import pytest
from helpers import run_app
from textual.widgets import Input

pytestmark = pytest.mark.ui


def test_letters_are_typed_inside_a_text_field():
    async def scenario(app, pilot):
        app.query_one("#character-name", Input).focus()
        await pilot.press("c", "s", "t")
        assert app.query_one("#character-name", Input).value == "cst"
        assert not app.query_one("#strain-section").collapsed

    run_app(scenario, size=(100, 45))

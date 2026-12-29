import pytest
from textual.color import Color

from wid.ui.outcomes import MIN_CONTRAST, contrast_ratio, readable

WHITE = Color(255, 255, 255)
BLACK = Color(0, 0, 0)


@pytest.mark.parametrize("background", [WHITE, BLACK])
def test_unreadable_colour_moves_away_from_the_background(background):
    faint = Color(180, 180, 100) if background == WHITE else Color(60, 60, 20)

    result = readable(faint, background)

    assert contrast_ratio(faint, background) < MIN_CONTRAST
    assert contrast_ratio(result, background) >= MIN_CONTRAST

from wid.formatting import (
    costs_line,
)
from wid.profiles import Genre


def test_costs_line_by_kit(saved_session_factory):
    heckboy = saved_session_factory(Genre.HECKBOY).session
    line = costs_line(heckboy.current_result, total_strain=1, total_corruption=0, tech_pieces=None)
    assert line == "Strain: +1 (session 1)"

    oldheart = saved_session_factory(Genre.OLDHEART).session
    line = costs_line(oldheart.current_result, total_strain=0, total_corruption=1, tech_pieces=None)
    assert line == "Corruption: +1 (session 1)"

    second_contact = saved_session_factory(Genre.SECOND_CONTACT).session
    second_contact.set_tech_name(1, "Drone")
    line = costs_line(
        second_contact.current_result,
        total_strain=0,
        total_corruption=0,
        tech_pieces=second_contact.tech.pieces,
    )
    assert line == "Tech remaining: Translator at 2, Drone at 3, Tech 3 at 3"

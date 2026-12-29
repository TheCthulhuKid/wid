import pytest
from pydantic import ValidationError

from wid.history import ROLL_ACTION, HistoryEntry, history_statistics


def test_an_entry_is_either_a_notice_or_an_action_with_its_result(saved_session_factory):
    result = saved_session_factory().session.current_result
    with pytest.raises(ValidationError):
        HistoryEntry(notice="x", result=result)


def test_an_unnamed_expertise_has_no_name_line(saved_session_factory):
    result = saved_session_factory().session.current_result
    unnamed = HistoryEntry(action=ROLL_ACTION, result=result)
    named = unnamed.replace(expertise_name="Lockpicking")
    assert len(str(named).splitlines()) == len(str(unnamed).splitlines()) + 1


def test_statistics_are_empty_without_a_test():
    assert history_statistics([HistoryEntry(notice="x")]) == ""

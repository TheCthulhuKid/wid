from wid.export import history_markdown
from wid.history import ROLL_ACTION, HistoryEntry
from wid.sessions import CharacterDetails


def test_an_export_holds_every_entry(saved_session_factory):
    result = saved_session_factory().session.current_result
    entries = [HistoryEntry(action=ROLL_ACTION, result=result), HistoryEntry(notice="Switched kit")]
    text = history_markdown("Friday", CharacterDetails(), entries)
    assert all(str(entry) in text for entry in entries)

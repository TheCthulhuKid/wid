import json
from pathlib import Path
from random import Random

import pytest
from helpers import read_saved

from wid import sessions
from wid.gm import GmGame
from wid.profiles import Genre
from wid.rolls import RollRequest
from wid.sessions import Role, SavedSession, file_role, parse_save, session_file_path


@pytest.mark.parametrize("genre", list(Genre))
def test_every_kit_saves_loads_and_keeps_playing(tmp_path, genre, saved_session_factory):
    original = saved_session_factory(genre)
    path = tmp_path / "campaign.json"
    original.save(path)
    restored = read_saved(path)
    assert restored.model_dump() == original.model_dump()
    restored.session.roll(restored.draft, rng=Random(3))


def test_save_before_the_first_roll(tmp_path, session_factory):
    draft = RollRequest(attribute="Composure", attribute_rank=2)
    saved = SavedSession(name="Ready to play", session=session_factory(), draft=draft)
    path = tmp_path / "unrolled.json"
    saved.save(path)
    assert read_saved(path).session.current_result is None


def test_invalid_or_corrupt_files_are_rejected(tmp_path, saved_session_factory):
    path = tmp_path / "invalid.json"
    path.write_text("not json", encoding="utf-8")
    with pytest.raises(ValueError):
        read_saved(path)
    data = saved_session_factory().model_dump(mode="json")
    data["version"] = SavedSession.model_fields["version"].default + 1
    with pytest.raises(ValueError, match="saved by a newer wid"):
        SavedSession.model_validate(data)
    with pytest.raises(ValueError, match="unknown save kind"):
        parse_save('{"kind": "referee"}', SavedSession)
    del data["version"]
    with pytest.raises(ValueError, match="has no version"):
        parse_save(json.dumps(data), SavedSession)


def test_an_older_save_loads_without_notes(tmp_path, saved_session_factory):
    data = saved_session_factory().model_dump(mode="json")
    path = tmp_path / "notes.json"
    data.pop("notes")
    data["version"] = 1
    path.write_text(json.dumps(data), encoding="utf-8")
    older = read_saved(path)
    assert (older.notes, older.version) == ("", SavedSession.model_fields["version"].default)


def test_a_save_named_from_the_home_folder_opens_in_its_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    GmGame().saved_session("GM").save(tmp_path / "gm.json")
    assert file_role("~/gm.json") is Role.GM


def test_a_windows_path_opens_from_its_drive_in_wsl(monkeypatch):
    monkeypatch.setattr(sessions, "IN_WSL", True)
    path = session_file_path(r"C:\Users\Ada\Downloads\session.json")
    assert path == Path("/mnt/c/Users/Ada/Downloads/session.json")

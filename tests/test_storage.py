import pytest

from wid.storage import write_text


def names(directory):
    return sorted(path.name for path in directory.iterdir())


def test_writes_a_new_file_and_refuses_to_replace_it_unless_asked(tmp_path):
    path = tmp_path / "data.json"
    write_text(path, "first")
    assert path.read_text(encoding="utf-8") == "first"
    assert names(tmp_path) == ["data.json"]

    with pytest.raises(FileExistsError):
        write_text(path, "second")
    assert path.read_text(encoding="utf-8") == "first"
    assert names(tmp_path) == ["data.json"]

    write_text(path, "second", overwrite=True)
    assert path.read_text(encoding="utf-8") == "second"


def test_works_without_hard_links_or_chmod(tmp_path, monkeypatch):
    def refuse(*args):
        raise PermissionError("unsupported")

    monkeypatch.setattr("wid.storage.os.link", refuse)
    monkeypatch.setattr("wid.storage.os.chmod", refuse)
    path = tmp_path / "data.json"

    write_text(path, "first")
    with pytest.raises(FileExistsError):
        write_text(path, "second")
    assert path.read_text(encoding="utf-8") == "first"
    assert names(tmp_path) == ["data.json"]

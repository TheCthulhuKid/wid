import sys
import types
from pathlib import Path

RELEASE = Path(__file__).resolve().parents[1] / "release"
SPEC = RELEASE / "wid.spec"


class Recorder:
    """Stands in for a PyInstaller build class and remembers how it was called."""

    def __init__(self, *args, **kwargs):
        self.args, self.kwargs = args, kwargs

    def __getattr__(self, name):
        return []  # the pure, scripts, binaries and datas lists of an Analysis result


def run_spec(monkeypatch, tmp_path, platform, onedir=None):
    """Execute release/wid.spec with PyInstaller's build classes replaced by recorders."""
    hooks = types.ModuleType("PyInstaller.utils.hooks")
    hooks.collect_data_files = lambda package: [(f"{package}.data", package)]
    hooks.collect_submodules = lambda package: [f"{package}.sub"]
    hooks.copy_metadata = lambda package: [(f"{package}.dist-info", package)]
    monkeypatch.setitem(sys.modules, "PyInstaller.utils.hooks", hooks)
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setattr(sys, "path", list(sys.path))
    if onedir is None:
        monkeypatch.delenv("WID_ONEDIR", raising=False)
    else:
        monkeypatch.setenv("WID_ONEDIR", "1" if onedir else "0")
    namespace = {
        "SPECPATH": str(RELEASE),
        "workpath": str(tmp_path / "work"),
        "Analysis": Recorder,
        "PYZ": Recorder,
        "EXE": Recorder,
        "COLLECT": Recorder,
    }
    exec(compile(SPEC.read_text(encoding="utf-8"), str(SPEC), "exec"), namespace)  # noqa: S102
    return namespace


def test_the_spec_bundles_the_data_textual_and_wid_need(monkeypatch, tmp_path):
    namespace = run_spec(monkeypatch, tmp_path, "linux")

    datas = [name for name, _ in namespace["datas"]]
    assert {"wid.data", "textual.data", "wid.dist-info", "textual.dist-info"} <= set(datas)
    assert "textual.sub" in namespace["hiddenimports"]
    assert "uvicorn.sub" in namespace["hiddenimports"]

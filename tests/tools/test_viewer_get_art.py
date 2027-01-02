"""`viewer/tools/get_art.py`: the viewer's picture folder is put in place whole or not at all."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "viewer" / "tools" / "get_art.py"
_SPEC = importlib.util.spec_from_file_location("viewer_get_art", SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
get_art = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(get_art)


def _made_up_export(catalog_id: str, release_id: str, out_dir: Path) -> None:
    out_dir.mkdir()
    (out_dir / "runtime_manifest.json").write_text(json.dumps([catalog_id, release_id]), encoding="utf-8")


def _failing_export(catalog_id: str, release_id: str, out_dir: Path) -> None:
    out_dir.mkdir()
    (out_dir / "runtime_manifest.json").write_text("half", encoding="utf-8")
    raise subprocess.CalledProcessError(2, "export-runtime")


def _tree(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def test_the_pinned_release_and_the_ground_rules_are_put_in_place(tmp_path: Path) -> None:
    """The export of the pinned release, the rules beside it."""
    target = tmp_path / "art" / "export"
    get_art.get_art(target, export=_made_up_export)
    assert json.loads((target / "runtime_manifest.json").read_text(encoding="utf-8")) == ["pilot", "rc-0013"]
    assert (target / "ground_rules.json").read_bytes() == get_art.RULES_FILE.read_bytes()
    assert (target / ".gdignore").exists()


def test_twice_gives_the_same_and_leaves_nothing_beside_it(tmp_path: Path) -> None:
    """A second run replaces the folder."""
    target = tmp_path / "art" / "export"
    get_art.get_art(target, export=_made_up_export)
    first = _tree(target)
    (target / "stale.png").write_bytes(b"old")
    get_art.get_art(target, export=_made_up_export)
    assert _tree(target) == first
    assert [path.name for path in target.parent.iterdir()] == ["export"]


def test_a_failed_export_leaves_no_half_result(tmp_path: Path) -> None:
    """Nothing new, and the folder from before stays."""
    target = tmp_path / "art" / "export"
    with pytest.raises(subprocess.CalledProcessError):
        get_art.get_art(target, export=_failing_export)
    assert list(target.parent.iterdir()) == []
    get_art.get_art(target, export=_made_up_export)
    first = _tree(target)
    with pytest.raises(subprocess.CalledProcessError):
        get_art.get_art(target, export=_failing_export)
    assert _tree(target) == first

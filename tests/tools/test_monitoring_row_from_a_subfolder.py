"""A row written while the shell is in a subfolder goes where the same row goes from the checkout's root
(TCK-20261224-MONITORING-ROW-FROM-A-SUBFOLDER-LANDS-IN-A-STRAY-FOLDER). Real repository and worktree, real writers."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (_REPO_ROOT, _REPO_ROOT / "tools" / "agent-monitoring", _REPO_ROOT / "tools" / "sessions"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import boundary  # noqa: E402
import manual_actions  # noqa: E402
import monitoring_batch_identifier as mbi  # noqa: E402
import monitoring_store as store  # noqa: E402

_write_event = boundary.write_event  # taken at import: conftest.py redirects the module attribute per test

WRITERS = {
    "role_boundary": lambda row: _write_event(row),
    "governing_edits": lambda row: _write_event(row, family="governing_edits.jsonl"),
    "manual_actions": lambda row: manual_actions._write(row),
}


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), "-c", "user.email=t@example.com", "-c", "user.name=T", *args],
                   check=True, capture_output=True)


@pytest.fixture(params=["main checkout", "worktree"])
def checkout(request, tmp_path, monkeypatch) -> Path:
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q", "-b", "main")
    _git(main, "commit", "-q", "--allow-empty", "-m", "init")
    root = main
    if request.param == "worktree":
        root = tmp_path / "wt"
        _git(main, "worktree", "add", "-q", "-b", "wt-branch", str(root))
    (root / "frontend" / "src").mkdir(parents=True)
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setattr(mbi, "_cache", {})
    return root


def _rows(base: Path) -> dict[str, list[dict]]:
    """Every monitoring row file below `base`, by its path."""
    return {str(p.relative_to(base)): [json.loads(line) for line in p.read_text().splitlines()]
            for p in sorted(base.rglob("*.jsonl"))}


@pytest.mark.parametrize("kind", WRITERS)
@pytest.mark.parametrize("mode", store.MODES)
def test_a_row_from_a_subfolder_joins_the_row_from_the_root(checkout, tmp_path, monkeypatch, kind, mode):
    monkeypatch.setattr(store, "MODE", mode)
    monkeypatch.chdir(checkout)
    assert WRITERS[kind]({"from": "root"})
    files = set(_rows(tmp_path))
    monkeypatch.chdir(checkout / "frontend" / "src")
    assert WRITERS[kind]({"from": "subfolder"})

    after = _rows(tmp_path)
    assert set(after) == files
    assert len(files) == (2 if mode == "both" else 1)
    assert all(rows == [{"from": "root"}, {"from": "subfolder"}] for rows in after.values())
    assert any("/only/" in name for name in files) == (mode == "store")


def test_the_target_is_relative_at_the_root_and_absolute_below_it(checkout, monkeypatch):
    monkeypatch.chdir(checkout)
    at_root = mbi.resolve_write_target("tools", iso_week="2026-W52")
    assert not at_root.is_absolute()
    monkeypatch.chdir(checkout / "frontend")
    assert mbi.resolve_write_target("tools", iso_week="2026-W52") == checkout / at_root
    assert mbi.resolve_write_target("tools", iso_week="2026-W52", cwd=checkout / "frontend") == checkout / at_root


def test_outside_any_repository_the_target_stays_relative_to_the_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(mbi, "_cache", {})
    monkeypatch.chdir(tmp_path)
    target = mbi.resolve_write_target("tools", iso_week="2026-W52")
    assert target.as_posix() == "agent-working/agent-monitoring/data/2026-W52/detached-unknown.tools.jsonl"


def test_a_refusal_recorded_in_a_subfolder_is_read_from_the_root_and_from_the_subfolder(checkout, monkeypatch):
    monkeypatch.setattr(store, "MODE", "store")
    monkeypatch.chdir(checkout / "frontend")
    row = {"category": manual_actions.REFUSAL_CATEGORY, "seat": "seat", "type": "push", "refused_at": "2026-12-24T00:00:00Z"}
    assert manual_actions._write(row)
    assert len(manual_actions.load_refusals()) == 1
    monkeypatch.chdir(checkout)
    assert len(manual_actions.load_refusals()) == 1

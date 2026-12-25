"""TCK-20261224-MONITORING-ROW-FROM-A-SUBFOLDER: a row written below the checkout's root belongs to the checkout."""
from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING
from tools.sessions import boundary

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(_REPO_ROOT / "tools" / "agent-monitoring"))

import manual_actions  # noqa: E402
import monitoring_batch_identifier as batch  # noqa: E402
import monitoring_store as store  # noqa: E402

_WRITE_EVENT = boundary.write_event  # the real one: the autouse `governing_sink` fixture patches the module name
WRITERS: dict[str, Callable[[dict], bool]] = {
    "governing_edits": lambda row: _WRITE_EVENT(row, family="governing_edits.jsonl"),
    "role_boundary": _WRITE_EVENT,
    "manual_actions": manual_actions._write,
}


@pytest.fixture
def checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    root = tmp_path / "repo"
    (root / "frontend" / "src").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "work", str(root)], check=True, capture_output=True)
    yield root


def _written(root: Path, kind: str) -> dict[str, list[int]]:
    """Every file holding rows of `kind` anywhere under the clone (git shards and store), relative to its root."""
    return {str(path.relative_to(root)): [json.loads(line)["n"] for line in path.read_text().splitlines()]
            for path in sorted(root.rglob(f"*{kind}.jsonl"))}


@pytest.mark.parametrize("mode", ["both", "store"])
@pytest.mark.parametrize("kind", sorted(WRITERS))
def test_a_subfolder_row_lands_where_a_root_row_does(checkout: Path, monkeypatch: pytest.MonkeyPatch,
                                                     kind: str, mode: str) -> None:
    monkeypatch.setattr(store, "MODE", mode)
    for n, cwd in enumerate([checkout, checkout / "frontend" / "src"]):
        monkeypatch.chdir(cwd)
        assert WRITERS[kind]({"n": n})
    files = _written(checkout, kind)
    assert not [name for name in files if name.startswith("frontend")]
    assert list(files.values()) == [[0, 1]] * (2 if mode == "both" else 1)
    assert any(name.startswith(f".git/{store.STORE_DIRNAME}/") for name in files)


@pytest.mark.parametrize("kind", sorted(WRITERS))
def test_a_subfolder_row_in_a_worktree_joins_the_worktrees_shard(checkout: Path, tmp_path: Path,
                                                                 monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    subprocess.run(["git", "-C", str(checkout), "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-q",
                    "--allow-empty", "-m", "c"], check=True, capture_output=True)
    worktree = tmp_path / "wt"
    subprocess.run(["git", "-C", str(checkout), "worktree", "add", "-q", "-b", "wt-branch", str(worktree)],
                   check=True, capture_output=True)
    assert (worktree / ".git").is_file()
    (worktree / "frontend").mkdir()
    monkeypatch.setattr(store, "MODE", "both")
    for n, cwd in enumerate([worktree, worktree / "frontend"]):
        monkeypatch.chdir(cwd)
        assert WRITERS[kind]({"n": n})
    in_worktree = _written(worktree, kind)
    assert list(in_worktree.values()) == [[0, 1]]
    assert next(iter(in_worktree)).endswith(f"/wt-branch.{kind}.jsonl") and not next(iter(in_worktree)).startswith("frontend")
    assert list(_written(checkout, kind).values()) == [[0, 1]]  # the store copy, in the clone's git directory


def test_a_refusal_recorded_in_a_subfolder_is_found_from_there_and_from_the_root(checkout: Path,
                                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store, "MODE", "store")
    monkeypatch.chdir(checkout / "frontend")
    assert manual_actions._write({"category": manual_actions.REFUSAL_CATEGORY, "seat": "s", "type": "push",
                                  "refused_at": "2026-12-24T00:00:00Z"})
    assert len(manual_actions.load_refusals()) == 1
    monkeypatch.chdir(checkout)
    assert len(manual_actions.load_refusals()) == 1


def test_the_path_from_the_root_and_outside_a_repository_is_unchanged(checkout: Path, tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    relative = AGENT_MONITORING / "data" / "2026-W52" / "work.tools.jsonl"
    monkeypatch.chdir(checkout)
    assert batch.resolve_write_target("tools", iso_week="2026-W52") == relative
    assert batch.resolve_write_target("tools", iso_week="2026-W52", cwd=checkout) == checkout / relative
    outside = tmp_path / "plain" / "sub"
    outside.mkdir(parents=True)
    monkeypatch.chdir(outside)
    assert batch.resolve_write_target("tools", iso_week="2026-W52").parent == relative.parent
    assert batch.resolve_write_target("tools", iso_week="2026-W52", cwd=outside).parent == outside / relative.parent


def test_the_root_is_found_without_a_subprocess(checkout: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("the resolver ran a subprocess")

    monkeypatch.setattr(subprocess, "run", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    target = batch.resolve_write_target("tools", iso_week="2026-W52", cwd=checkout / "frontend" / "src")
    assert target == checkout / AGENT_MONITORING / "data" / "2026-W52" / "work.tools.jsonl"

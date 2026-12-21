"""tools/sessions/graph_rebuild.py: when it skips, what it runs, and the build line (graphify and the gate are faked)."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

import pytest

from tools.sessions import graph_rebuild as gr


def _git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root,
                         check=True, capture_output=True, text=True)
    return out.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A main checkout on `main` with one commit and memory to spare."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "commit", "-qm", "seed", "--allow-empty")
    monkeypatch.setattr(gr, "available_mb", lambda: gr.MIN_AVAILABLE_MB + 1)
    return tmp_path


def _gate(root: Path, code: int) -> dict[str, str]:
    gate = root / "gate.sh"
    gate.write_text(f"rpg_host_gate() {{ return {code}; }}\n")
    return {gr.GATE_ENV: str(gate)}


def test_runs_when_on_main_and_the_gate_is_free(repo: Path) -> None:
    """Main checkout, on main, free gate or no gate."""
    assert gr.skip_reason(repo, _gate(repo, 0)) is None
    assert gr.skip_reason(repo, {gr.GATE_ENV: ""}) is None


@pytest.mark.parametrize(("code", "says"), [(9, "busy"), (1, "busy")])
def test_skips_on_a_busy_gate(repo: Path, code: int, says: str) -> None:
    """Any non-zero gate return skips."""
    assert says in gr.skip_reason(repo, _gate(repo, code))


def test_skips_on_a_missing_gate_another_branch_or_low_memory(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The other reasons to skip."""
    assert "missing" in gr.skip_reason(repo, {gr.GATE_ENV: str(repo / "none.sh")})
    monkeypatch.setattr(gr, "available_mb", lambda: 10)
    assert "MemAvailable" in gr.skip_reason(repo, _gate(repo, 0))
    _git(repo, "switch", "-qc", "other")
    assert "not main" in gr.skip_reason(repo, _gate(repo, 0))


def test_skips_in_a_worktree(repo: Path) -> None:
    """Only the main checkout rebuilds."""
    _git(repo, "worktree", "add", "-q", str(repo / "wt"), "-b", "side")
    assert "not the main checkout" in gr.skip_reason(repo / "wt", {gr.GATE_ENV: ""})


def test_rebuild_runs_update_then_prune_and_stops_on_a_failure(tmp_path: Path) -> None:
    """The command order and the failing return code."""
    def fake(codes: list[int], seen: list[list[str]]) -> Callable:
        def run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess:
            seen.append(command)
            return subprocess.CompletedProcess(command, codes[len(seen) - 1])
        return run

    seen: list[list[str]] = []
    assert gr.rebuild(tmp_path, run=fake([0, 0], seen)) == 0
    assert seen[0][-2:] == ["update", "."] and seen[1][-1].endswith("graphify_prune.py")
    failed: list[list[str]] = []
    assert gr.rebuild(tmp_path, run=fake([3, 0], failed)) == 3 and len(failed) == 1


def test_build_line_with_and_without_a_report(repo: Path) -> None:
    """No report, no line."""
    assert gr.build_line(repo) == ""
    sha = _git(repo, "rev-parse", "--short", "HEAD")
    _git(repo, "commit", "-qm", "later", "--allow-empty")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    (repo / "graphify-out").mkdir()
    (repo / gr.REPORT_REL).write_text(f"## Graph Freshness\n- Built from commit: `{sha}`\n")
    assert gr.build_line(repo) == f"shared graph built at {sha}, 1 commits behind origin/main."

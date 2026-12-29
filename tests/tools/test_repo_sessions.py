"""TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE: which transcripts count.

Every transcript is synthetic and built in `tmp_path`; no real one is read.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
for _entry in (_REPO_ROOT, _REPO_ROOT / "tools" / "agent-monitoring"):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

import real_token_usage as rtu  # noqa: E402
import token_report as tr  # noqa: E402

from tools.sessions import context_size as cs  # noqa: E402

OUTSIDE = "-mnt-data2-rpg-wt-lane-a"
TREE = "/mnt/data2/rpg-wt/lane-a"
OTHER = "-home-someone-other-project"
SEAT = "rpg-implementer"


def _rows(cwd: str = "", name: str = "") -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = [{"type": "agent-name", "agentName": name}] if name else []
    rows.append({"type": "user", "cwd": cwd, "message": {"content": "x"}})
    rows.append({"type": "assistant", "timestamp": "2026-01-02T00:00:00Z", "cwd": cwd,
                 "message": {"id": "m", "usage": {"input_tokens": 5}, "content": []}})
    return rows


def _write(root: Path, folder: str, relative: str, rows: List[Dict[str, Any]]) -> Path:
    path = root / folder / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def _sessions(run_ids: Optional[List[str]] = None) -> rtu.RepoSessions:
    return rtu.RepoSessions(worktrees=[TREE], seat_names=[SEAT], run_ids=run_ids or [])


@pytest.mark.parametrize(("cwd", "name", "run_ids"), [
    (TREE, "", []),
    (f"{TREE}/tools", "", []),
    ("/gone/worktree", SEAT, []),
    ("/gone/worktree", "", ["s1"]),
], ids=["worktree", "subfolder", "seat-name", "run-record"])
def test_a_session_outside_the_repository_folder_counts(tmp_path: Path, cwd: str, name: str,
                                                        run_ids: List[str]) -> None:
    """AC1: each of the three marks is enough on its own, and the seat overview shows the session."""
    path = _write(tmp_path, OUTSIDE, "s1.jsonl", _rows(cwd, name))
    assert list(rtu.iter_transcript_files(tmp_path, sessions=_sessions(run_ids))) == [path]
    assert [row["session_id"] for row in cs.seat_rows(tmp_path, sessions=_sessions(run_ids))] == ["s1"]


def test_unrelated_and_probe_sessions_do_not_count(tmp_path: Path) -> None:
    """AC1: another project never; a probe or scratch folder never, whatever its session says."""
    _write(tmp_path, OTHER, "s1.jsonl", _rows("/home/someone/other-project", "someone-else"))
    _write(tmp_path, f"{OUTSIDE}-probe", "s2.jsonl", _rows(TREE, SEAT))
    _write(tmp_path, "-tmp-x-rpg-based-simulation-y-scratchpad", "s3.jsonl", _rows(TREE, SEAT))
    assert list(rtu.iter_transcript_files(tmp_path, sessions=_sessions(["s2"]))) == []
    assert cs.seat_rows(tmp_path, sessions=_sessions(["s2"])) == []


def test_a_subagent_file_follows_its_parent(tmp_path: Path) -> None:
    """The parent decides for the subagent, to count it and to leave it out."""
    inside = _write(tmp_path, OUTSIDE, "s1.jsonl", _rows(TREE))
    inside_sub = _write(tmp_path, OUTSIDE, "s1/subagents/agent-a.jsonl", _rows("/elsewhere"))
    _write(tmp_path, OTHER, "s2.jsonl", _rows("/elsewhere"))
    _write(tmp_path, OTHER, "s2/subagents/agent-b.jsonl", _rows(TREE, SEAT))
    assert sorted(rtu.iter_transcript_files(tmp_path, sessions=_sessions())) == sorted([inside, inside_sub])


def test_the_report_lists_the_start_folders_read_and_left_out(tmp_path: Path,
                                                              capsys: pytest.CaptureFixture[str]) -> None:
    """A folder that is missed shows, with its number of transcripts."""
    root = tmp_path / "projects"
    _write(root, "-x-rpg-based-simulation", "a.jsonl", _rows())
    _write(root, OUTSIDE, "b.jsonl", _rows("/gone/worktree", SEAT))
    _write(root, OTHER, "c.jsonl", _rows("/elsewhere"))
    _write(root, OTHER, "d.jsonl", _rows("/elsewhere"))
    prs = tmp_path / "prs.json"
    prs.write_text("[]")
    assert tr.main(["--root", str(root), "--runs-dir", str(tmp_path / "none"), "--pr-data", str(prs),
                    "--until", "2026-01-09T00:00:00Z"]) == 0
    out = capsys.readouterr().out
    assert f"| {OUTSIDE} | 1 | 0 |" in out
    assert "| -x-rpg-based-simulation | 1 | 0 |" in out
    assert f"| {OTHER} | 0 | 2 |" in out

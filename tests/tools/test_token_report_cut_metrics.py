"""Tests for the cut metrics of token_report (TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS, steps 3-5).

The one real input is `fixtures/token_report_headless_spike_s1.jsonl`: the transcript of a `claude -p` run from
the headless spike (a fresh start and one resume), with every text and tool input removed. Everything else is
built here. `gh` and `git log` are never run.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_MONITORING_TOOLS_DIR = _REPO_ROOT / "tools" / "agent-monitoring"
if str(_MONITORING_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_MONITORING_TOOLS_DIR))

import token_report as tr  # noqa: E402
import token_report_metrics as tm  # noqa: E402
from token_report_runs import load_runs  # noqa: E402

SPIKE = Path(__file__).resolve().parent / "fixtures" / "token_report_headless_spike_s1.jsonl"
SPIKE_SESSION = "bc1af7b4-ab24-4147-9a52-585d98d780db"
PROJECT = "-mnt-data-Working-rpg-based-simulation"
TICKET = "TCK-20260101-ALPHA-THING"
LINES = (200, 1000)


@pytest.fixture(autouse=True)
def _no_git(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tr, "changed_lines", lambda since, until, repo: LINES)


@pytest.fixture
def spike(tmp_path: Path) -> Tuple[Path, Path]:
    """(transcript root holding the spike session, run record directory naming it)."""
    root = tmp_path / "projects"
    (root / PROJECT).mkdir(parents=True)
    (root / PROJECT / f"{SPIKE_SESSION}.jsonl").write_text(SPIKE.read_text())
    runs = tmp_path / "_runs"
    folder = runs / TICKET / "r1"
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({
        "run_id": "r1", "session_id": SPIKE_SESSION, "seat": "agent-working-implementer-9",
        "role": "agent-working-implementer", "ticket_id": TICKET, "phase": "build"}))
    return root, runs


def _main(root: Path, runs: Path, tmp_path: Path, prs: List[Dict[str, Any]], *extra: str) -> Dict[str, Any]:
    data, out = tmp_path / "prs.json", tmp_path / "out.json"
    data.write_text(json.dumps(prs))
    assert tr.main(["--root", str(root), "--runs-dir", str(runs), "--pr-data", str(data), "--json", str(out), *extra]) == 0
    return json.loads(out.read_text())


def test_spike_transcript_is_attributed_and_its_openings_are_planner_dispatch(
        spike: Tuple[Path, Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC3: role, slot, ticket and phase from the run record; neither opening counts as a typed prompt."""
    root, runs = spike
    data = _main(root, runs, tmp_path, [], "--until", "2026-12-21T00:00:00Z")
    scan = tr.scan_transcripts(root, tr.Matcher([]), 2e9, load_runs(runs))
    assert [m.turn.trigger for m in scan.messages.values()] == [tr.DISPATCH, tr.DISPATCH]
    out = capsys.readouterr().out
    assert f"| r1 | {TICKET} | build | agent-working-implementer | agent-working-implementer-9 | 2 |" in out
    peer = data["windows"]["window"]["split"]["peer"]["implementer"]
    assert (peer["turns"], peer["peer_turns"], peer["dispatch_turns"]) == (2, 0, 2)
    assert (peer["turn_share"], peer["dispatch_share"]) == (0.0, 1.0)


def test_a_headless_session_without_a_run_record_stays_a_user_turn(spike: Tuple[Path, Path]) -> None:
    """Without a record nothing says a planner started it."""
    root, runs = spike
    scan = tr.scan_transcripts(root, tr.Matcher([]), 2e9, load_runs(runs / "none"))
    assert {m.turn.trigger for m in scan.messages.values()} == {"user"}


def test_unreadable_and_partial_run_records_are_skipped(tmp_path: Path) -> None:
    """A bad record drops that run only."""
    for name, text in (("r1", "not json"), ("r2", json.dumps({"run_id": "r2", "session_id": "s"}))):
        (tmp_path / TICKET / name).mkdir(parents=True)
        (tmp_path / TICKET / name / "run.json").write_text(text)
    assert load_runs(tmp_path) == {}


def test_start_context_is_the_first_message_of_the_session(spike: Tuple[Path, Path], tmp_path: Path) -> None:
    """AC2: input + cache read + cache write of the first answer: 2 + 0 + 45852."""
    root, runs = spike
    data = _main(root, runs, tmp_path, [], "--until", "2026-12-21T00:00:00Z")
    start = data["windows"]["window"]["start"]
    assert start["implementer"] == {"sessions": 1, "median": 45854}
    assert start["coordination"] == {"sessions": 0, "median": None}


def test_changed_lines_adds_added_and_deleted_and_counts_binary_as_zero() -> None:
    """numstat rows summed; a failing git gives no number."""
    seen: List[List[str]] = []

    def run(command: List[str], **kwargs: Any) -> "subprocess.CompletedProcess[str]":
        seen.append(command)
        text = "3\t4\tsrc/a.py\n-\t-\tdata/b.bin\n" if "--" in command else "3\t4\tsrc/a.py\n10\t0\tdocs/c.md\n"
        return subprocess.CompletedProcess(command, 0, text, "")

    assert tm.changed_lines(0, 86400, Path("/repo"), run) == (7, 17)
    assert "--since=1970-01-01T00:00:00Z" in seen[0]
    assert tm.changed_lines(0, 1, Path("/repo"), lambda c, **k: subprocess.CompletedProcess(c, 128, "", "")) == (None, None)


def _pr(number: int, day: int, src: int) -> Dict[str, Any]:
    stamp = f"2026-01-{day:02d}T00:00:00Z"
    files = [{"path": "src/a.py", "additions": src, "deletions": 0}] if src else []
    return {"number": number, "headRefName": f"feature-{number}", "additions": src + 5, "deletions": 0,
            "createdAt": stamp, "mergedAt": stamp,
            "files": [*files, {"path": "docs/x.md", "additions": 5, "deletions": 0}]}


def _rpg_session(root: Path, name: str, day: int, output: int, branch: str) -> None:
    usage = {"input_tokens": 0, "output_tokens": output, "cache_read_input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}}
    (root / PROJECT).mkdir(parents=True, exist_ok=True)
    stamp = f"2026-01-{day:02d}T00:00:00Z"
    (root / PROJECT / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in (
        {"type": "agent-name", "agentName": "rpg-planner"},
        {"type": "assistant", "timestamp": stamp, "gitBranch": branch,
         "message": {"id": name, "model": "claude-sonnet-5-6", "usage": usage, "content": []}})))


def _compare(tmp_path: Path, after_output: int) -> Dict[str, Any]:
    root = tmp_path / "projects"
    _rpg_session(root, "before", 2, 1000, "feature-1")
    _rpg_session(root, "after", 6, after_output, "feature-2")
    return _main(root, tmp_path / "none", tmp_path, [_pr(1, 3, 10), _pr(2, 7, 10), _pr(3, 7, 0)],
                 "--until", "2026-01-09T00:00:00Z", "--compare-at", "2026-01-05T00:00:00Z", "--days", "4")


def test_window_metrics_per_pr_per_line_and_per_day(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC2: hand sums for each metric; modelled cost of output is 10 USD per million tokens."""
    after = _compare(tmp_path, 1000)["windows"]["after"]["metrics"]
    assert (after["prs"], after["src_prs"], after["prs_per_day"], after["src_prs_per_day"]) == (2, 1, 0.5, 0.25)
    assert (after["rpg_tokens"], after["rpg_cost"]) == (1000, pytest.approx(0.01))
    assert (after["rpg_tokens_per_src_pr"], after["rpg_cost_per_src_pr"]) == (1000, pytest.approx(0.01))
    assert (after["rpg_tokens_per_src_line"], after["rpg_cost_per_src_line"]) == (5, pytest.approx(0.00005))
    assert after["rpg_cost_per_line"] == pytest.approx(0.00001)
    out = capsys.readouterr().out
    assert "## Per merged PR: per changed line" in out
    assert "| #2 | 10 | 15 | 100 |" in out


def test_compare_says_no_change_inside_the_band(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC7: 5% more is inside the 15% band."""
    _compare(tmp_path, 1050)
    out = capsys.readouterr().out
    assert "| RPG cost (modelled) per src PR | 0.0100 | 0.0105 | +5% |" in out
    assert "No cost-weighted change: cost per src PR +5% and cost per changed src+data line +5%" in out


def test_compare_reports_a_change_outside_the_band(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC7: 40% fewer is a change, and the plain "no change" sentence is absent."""
    _compare(tmp_path, 600)
    out = capsys.readouterr().out
    assert "Cost-weighted change outside the ±15% noise band (RPG seats): cost per src PR -40%" in out
    assert "No cost-weighted change" not in out


@pytest.mark.parametrize("before", [None, 0])
def test_a_figure_without_a_base_is_not_judged(before: Optional[int]) -> None:
    """A missing or zero before-figure has no relative change."""
    window = {"metrics": {key: before for _, key in tm.JUDGED}}
    assert tm.verdict(window, window, 0.1).startswith("Cost-weighted change cannot be judged")

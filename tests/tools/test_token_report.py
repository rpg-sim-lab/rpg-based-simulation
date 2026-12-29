"""Tests for tools/agent-monitoring/token_report.py (TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE).

Every transcript here is synthetic and built in the test. No real transcript is read and `gh` is never
run. Every free-text field carries SENTINEL, so any leak of message text into the output fails.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Hashable, List, Optional, Tuple

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_MONITORING_TOOLS_DIR = _REPO_ROOT / "tools" / "agent-monitoring"
if str(_MONITORING_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_MONITORING_TOOLS_DIR))

import token_report as tr  # noqa: E402
from token_report_metrics import merged_pr_files  # noqa: E402

from tools.agent_working_paths import TICKETS, posix  # noqa: E402

SENTINEL = "zzsentinelzz"
PROJECT = "-mnt-data-Working-rpg-based-simulation"
TICKET = "TCK-20260101-ALPHA-THING"
_FETCH = tr.fetch_pull_requests
_ADD = tr.add_files
DONE_DIR = posix(TICKETS / "done")


def _ts(day: int, hour: int = 0) -> str:
    return f"2026-01-{day:02d}T{hour:02d}:00:00Z"


def _epoch(day: int, hour: int = 0) -> float:
    value = tr.parse_time(_ts(day, hour))
    assert value is not None
    return value


def _user(day: int, origin: str, text: str = "") -> Dict[str, Any]:
    return {"type": "user", "timestamp": _ts(day), "turnOrigin": origin,
            "message": {"role": "user", "content": f"{SENTINEL} {text}"}}


def _result(day: int) -> Dict[str, Any]:
    return {"type": "user", "timestamp": _ts(day), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t", "content": f"{SENTINEL} S10 #2"}]}}


def _usage(n: int) -> Dict[str, int]:
    """cache read 1000n, cache write 100n, input 10n, output n; all four sum to 1111n."""
    return {"cache_read_input_tokens": 1000 * n, "cache_creation_input_tokens": 100 * n,
            "input_tokens": 10 * n, "output_tokens": n}


def _assistant(day: int, message_id: str, n: int, branch: str = "main",
               tool: Optional[Tuple[str, Dict[str, str]]] = None) -> Dict[str, Any]:
    block: Dict[str, Any] = {"type": "text", "text": SENTINEL}
    if tool:
        block = {"type": "tool_use", "id": "t", "name": tool[0], "input": {"note": SENTINEL, **tool[1]}}
    return {"type": "assistant", "timestamp": _ts(day), "gitBranch": branch, "requestId": message_id,
            "message": {"id": message_id, "usage": _usage(n), "content": [block]}}


def _write(root: Path, relative: str, rows: List[Any]) -> None:
    path = root / PROJECT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r if isinstance(r, str) else json.dumps(r) + "\n" for r in rows))


PR_DATA = [
    {"number": 1, "headRefName": "feature-one", "additions": 30, "deletions": 10, "createdAt": _ts(3),
     "mergedAt": _ts(6), "body": SENTINEL, "files": [{"path": f"{DONE_DIR}/{TICKET}.md"}]},
    {"number": 2, "headRefName": "feature-two", "additions": 5, "deletions": 0, "createdAt": _ts(3),
     "mergedAt": _ts(8), "files": []},
]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Three synthetic transcripts: an implementer, a planner and an unnamed session's subagent."""
    queued = {"type": "attachment", "timestamp": _ts(4), "attachment": {
        "type": "queued_command", "prompt": f"{SENTINEL} <cross-session-message> about #2"}}
    # Implementer: a typed turn on the PR's branch, then a peer turn that only replies.
    _write(tmp_path, "aaa.jsonl", [
        {"type": "agent-name", "agentName": "x-implementer"},
        _user(3, "human"),
        _assistant(3, "m1", 1, "feature-one"),
        # The same message over a second line: usage repeats, the tool is only here.
        _assistant(3, "m1", 1, "feature-one", ("Edit", {"file_path": "/repo/tools/x.py"})),
        _result(3),
        _user(4, "peer"),
        _assistant(4, "m2", 2, "main", ("SendMessage", {"message": f"merged {TICKET}"})),
        "not json " + SENTINEL + "\n",
        # After PR 1 merged: the branch no longer counts, nothing names a PR.
        _user(7, "task_notification"),
        _assistant(7, "m3", 3, "feature-one"),
    ])
    # Planner: names both PRs; an unrelated message arrives mid-turn.
    _write(tmp_path, "bbb.jsonl", [
        {"type": "custom-title", "customTitle": "y-planner"},
        _user(4, "peer", "about #1"),
        queued,
        _assistant(4, "m4", 4, "main", ("Bash", {"command": "pytest tests/tools"})),
        # One id copied into a second file is counted once.
        _assistant(4, "m1", 1, "main"),
    ])
    # A subagent of an unnamed session, on PR 2's branch.
    _write(tmp_path, "cccccccccc/subagents/agent-a1.jsonl", [
        {"type": "user", "timestamp": _ts(5), "isSidechain": True, "message": {"content": SENTINEL}},
        _assistant(5, "m5", 5, "feature-two"),
    ])
    return tmp_path


def _scan(root: Path, until: int = 9) -> tr.Scan:
    return tr.scan_transcripts(root, tr.Matcher(tr.pull_requests_from_json(PR_DATA)), _epoch(until))


def _totals(scan: tr.Scan, key: Callable[[tr.Message], Hashable]) -> Dict[Hashable, int]:
    out: Dict[Hashable, int] = {}
    for message in scan.messages.values():
        out[key(message)] = out.get(key(message), 0) + sum(message.usage)
    return out


def test_seat_and_trigger_totals_equal_hand_sums(root: Path) -> None:
    """AC1: per-seat and per-trigger totals equal hand sums."""
    scan = _scan(root)
    assert _totals(scan, lambda m: scan.seat(m.turn)) == {
        "x-implementer": 1111 * 6, "y-planner": 1111 * 4, "cccccccc": 1111 * 5}
    assert _totals(scan, lambda m: m.turn.trigger) == {
        "user": 1111 * 6, "peer_message": 1111 * 6, "bg_task": 1111 * 3}
    assert len(scan.messages) == 5
    assert scan.bad_lines == 1


def test_per_line_count_keeps_every_line(root: Path) -> None:
    """The per-line comparison counts repeats."""
    scan = _scan(root)
    assert sum(sum(usage) for _, usage in scan.line_usage) == 1111 * (15 + 1 + 1)


def test_stage_reads_tools_from_every_line_and_marks_relay(root: Path) -> None:
    """A tool on a later line sets the stage."""
    scan = _scan(root)
    stages = {key: m.turn.stage for key, m in scan.messages.items()}
    assert stages == {"m1": "implement", "m2": "relay", "m3": "unstaged", "m4": "test", "m5": "unstaged"}


def test_a_tool_call_beats_an_s_step_mention(tmp_path: Path) -> None:
    """An S9 or S10 mention sets the stage only where no tool call does, under its own label."""
    _write(tmp_path, "ddd.jsonl", [
        _user(3, "human", "run it under S9"),
        _assistant(3, "a", 1, tool=("Edit", {"file_path": "/repo/src/x.py"})),
        _user(3, "human", "the S9 approval"),
        _user(4, "human", "please do S10"),
        _assistant(4, "b", 1),
        _user(5, "human", "the S9 approval"),
        _assistant(5, "c", 1),
    ])
    scan = _scan(tmp_path)
    assert {key: m.turn.stage for key, m in scan.messages.items()} == {
        "a": "implement", "b": "close (mention only)", "c": "test (mention only)"}


@pytest.mark.parametrize(("command", "stage"), [
    ("pytest tests/tools -q", "test"),
    ("cd /w && $V/ruff check x.py", "test"),
    ("MYPY_CACHE_DIR=/c $V/python -m codebase.gates.mypy_gate", "test"),
    ("$PY -B -m pytest -q", "test"),
    ("grep -rn pytest tests/", None),
    ('pgrep -f "[p]ytest"', None),
    ("echo ruff mypy", None),
    ("git add -A && git commit -qm x", "close"),
    ("python3 tools/delivery/pr_render.py --check", "close"),
    ("grep -n 'git push' docs/x.md", None),
    ("gh pr view 1 --json files", "review"),
])
def test_only_a_program_that_runs_signals_a_stage(command: str, stage: Optional[str]) -> None:
    """A word inside a command is not a tool call."""
    assert tr._tool_signal("Bash", {"command": command}) == stage


def test_pr_shares_by_branch_then_by_mention(root: Path) -> None:
    """Branch until the merge, else the names in the turn."""
    scan = _scan(root)
    prs = tr.pull_requests_from_json(PR_DATA)
    by_branch = {pr.branch: [pr] for pr in prs}
    merged_at = {pr.number: pr.merged for pr in prs}
    shares = {key: tr.pr_shares(m, by_branch, merged_at)[0] for key, m in scan.messages.items()}
    assert shares == {
        "m1": {1: 1.0},          # branch, before the merge
        "m2": {1: 1.0},          # ticket id from the PR's done file
        "m3": {},                # same branch, after the merge
        "m4": {1: 0.5, 2: 0.5},  # turn names both: split
        "m5": {2: 1.0},
    }


def _run(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], *extra: str) -> str:
    data = tmp_path / "prs.json"
    data.write_text(json.dumps(PR_DATA))
    assert tr.main(["--root", str(root), "--pr-data", str(data), "--until", _ts(9), *extra]) == 0
    captured = capsys.readouterr()
    assert SENTINEL not in captured.out + captured.err
    return captured.out


def test_report_pr_rows_equal_hand_sums(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC1: per-PR rows equal hand sums."""
    out = _run(root, tmp_path, capsys)
    # PR 1: m1 1111 + m2 2222 + half of m4 2222 = 5555 over 40 lines; relay 2222 of 5555.
    assert "| #1 | 5,000 | 500 | 50 | 5 | 5,555 | 40 | 139 | 40% | 0 |  |" in out
    # PR 2: half of m4 2222 + m5 5555 = 7777 over 5 lines.
    assert "| #2 | 7,000 | 700 | 70 | 7 | 7,777 | 5 | 1,555 | 0% | 0 |  |" in out
    assert "| #1 | x-implementer 3,333; y-planner 2,222 |" in out
    assert "Attributed to no listed PR: 20% of the window's tokens." in out


def test_window_bounds_totals_but_not_pr_rows(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The window is by message timestamp; PR rows ignore it."""
    out = _run(root, tmp_path, capsys, "--days", "4", "--prs", "1", "2", "99")
    # Window is day 5 to day 9: only m3 and m5.
    assert "Messages (one per message id): 2. cache read: 8,000" in out
    assert "5,555 | 40" in out
    assert "Not found among merged PRs: #99." in out
    assert "not a subset of the window total" in out
    assert "oldest transcript timestamp: 2026-01-03T00:00Z" in out


def test_pr_opened_before_oldest_transcript_is_partial(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A PR older than the transcripts is marked."""
    early = [{**PR_DATA[0], "createdAt": _ts(1)}]
    data = tmp_path / "early.json"
    data.write_text(json.dumps(early))
    assert tr.main(["--root", str(root), "--pr-data", str(data), "--until", _ts(9)]) == 0
    assert "| partial |" in capsys.readouterr().out


def test_missing_root_and_failed_gh_are_stated(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch) -> None:
    """Both failures are stated, with exit 0."""
    assert tr.main(["--root", str(tmp_path / "absent"), "--pr-data", str(tmp_path / "none.json")]) == 0
    assert "unavailable" in capsys.readouterr().out

    def failing(*args: Any, **kwargs: Any) -> "subprocess.CompletedProcess[str]":
        return subprocess.CompletedProcess(args, 4, stdout="", stderr=SENTINEL)

    monkeypatch.setattr(tr, "fetch_pull_requests", lambda: _FETCH(failing))
    assert tr.main(["--root", str(root), "--until", _ts(9)]) == 0
    out = capsys.readouterr().out
    assert "Unavailable: gh exited 4." in out
    assert "## Per seat" in out
    assert SENTINEL not in out


def test_gh_list_has_an_explicit_limit_and_says_when_it_is_hit(root: Path, capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch) -> None:
    """The default limit of 30 is never used silently."""
    seen: Dict[str, List[str]] = {}
    fetched = ("files", "additions", "deletions")

    def full(command: List[str], **kwargs: Any) -> "subprocess.CompletedProcess[str]":
        if command[2] == "view":
            return subprocess.CompletedProcess(command, 0, stdout=json.dumps({k: PR_DATA[0][k] for k in fetched}), stderr="")
        seen["command"] = command
        listed = [{k: v for k, v in row.items() if k not in fetched} for row in PR_DATA]
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(listed), stderr="")

    monkeypatch.setattr(tr, "PR_LIMIT", 2)
    monkeypatch.setattr(tr, "fetch_pull_requests", lambda: _FETCH(full))
    monkeypatch.setattr(tr, "add_files", lambda rows, numbers: _ADD(rows, numbers, full))
    monkeypatch.setattr(tr, "merged_pr_files", lambda since, repo: {})
    assert tr.main(["--root", str(root), "--until", _ts(9)]) == 0
    assert seen["command"][seen["command"].index("--limit") + 1] == "2"
    # line counts for the whole list make GitHub answer 502: they come with each shown PR
    assert "additions" not in seen["command"][-1]
    assert "The PR list hit its limit of 2" in capsys.readouterr().out


# --- TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE ---

def _row(out: str, number: int) -> str:
    """The PR's line in the per-PR token table (the per-line table above it starts its rows the same way)."""
    table = out.split("## Per merged PR (heuristic)")[1]
    return next(line for line in table.splitlines() if line.startswith(f"| #{number} |"))


def test_a_pr_row_is_the_same_alone_and_with_others(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC1: m4's turn names both PRs, and PR 1 gets half of it either way."""
    alone = _run(root, tmp_path, capsys, "--prs", "1")
    both = _run(root, tmp_path, capsys, "--prs", "1", "2")
    assert _row(alone, 1) == _row(both, 1)
    assert "| 5,555 | 40 |" in _row(alone, 1)
    assert "2 merged PRs up to 2026-01-09T00:00Z, the oldest merged 2026-01-06T00:00Z." in alone


def test_a_message_after_the_merge_is_only_in_the_new_column(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC2: named after the merge (day 6), the tokens are not in the total."""
    _write(tmp_path, "ddd.jsonl", [
        _user(4, "human", "about #1"), _assistant(4, "a", 1),
        _user(7, "human", "about #1"), _assistant(7, "b", 2),
    ])
    out = _run(tmp_path, tmp_path, capsys, "--prs", "1")
    assert "| #1 | 1,000 | 100 | 10 | 1 | 1,111 | 40 | 28 | 0% | 2,222 | partial |" in out
    assert "Attributed to no listed PR: 67% of the window's tokens." in out


def test_a_printed_pr_older_than_the_set_is_named(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Opened before the oldest merge of the set: earlier PRs are missing from the split."""
    assert "opened before that oldest merge: #1, #2." in _run(root, tmp_path, capsys)
    late = [PR_DATA[0], {**PR_DATA[1], "createdAt": _ts(7)}]
    data = tmp_path / "late.json"
    data.write_text(json.dumps(late))
    assert tr.main(["--root", str(root), "--pr-data", str(data), "--until", _ts(9), "--prs", "2"]) == 0
    assert "opened before that oldest merge" not in capsys.readouterr().out


def test_with_gh_the_set_takes_ticket_ids_from_origin_main(root: Path, capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch) -> None:
    """An unlisted PR is matched by its ticket too, so PR 2's row does not depend on PR 1 being listed."""
    listed = [{k: v for k, v in row.items() if k != "files"} for row in PR_DATA]
    monkeypatch.setattr(tr, "fetch_pull_requests", lambda: ([dict(row) for row in listed], ""))
    monkeypatch.setattr(tr, "add_files", lambda rows, numbers: [])
    monkeypatch.setattr(tr, "merged_pr_files", lambda since, repo: {1: [f"{DONE_DIR}/{TICKET}.md"]})
    _write(root, "eee.jsonl", [_user(4, "human", f"{TICKET} and #2"), _assistant(4, "e", 2)])
    assert tr.main(["--root", str(root), "--until", _ts(9), "--prs", "2"]) == 0
    out = capsys.readouterr().out
    # half of m4 2222 + m5 5555 + half of e 2222
    assert "| 8,888 | 5 |" in _row(out, 2)
    assert "1 PRs of the set are not on the local origin/main" in out


def test_merged_pr_files_reads_the_squash_subjects() -> None:
    """One `git log`; a commit without `(#N)` is skipped, and a failing git gives None."""
    log = "\x01a: one (#7)\n\nx/a.md\nx/b.md\n\x01direct push\n\nc.py\n"

    def run(code: int) -> Callable[..., Any]:
        return lambda command, **kwargs: subprocess.CompletedProcess(command, code, stdout=log, stderr="")

    assert merged_pr_files(0.0, _REPO_ROOT, run(0)) == {7: ["x/a.md", "x/b.md"]}
    assert merged_pr_files(0.0, _REPO_ROOT, run(128)) is None


def test_ticket_ids_come_from_done_files_only() -> None:
    """A todo file or the PR body gives no ticket id."""
    rows = [{**PR_DATA[1], "body": TICKET, "files": [
        {"path": posix(TICKETS / "todos" / f"{TICKET}.md")}]}]
    assert tr.pull_requests_from_json(rows)[0].tickets == ()


# --- TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT: per-seat cost table ---

IMPLEMENTER = "agent-working-implementer"
PLANNER = "agent-working-planner"
PRIVATE_TITLE = "zzprivatetitlezz"


@pytest.fixture
def seats(tmp_path: Path) -> Path:
    """A seat split over two sessions by `/clear` with a large subagent, a second seat, and a non-roster session."""
    _write(tmp_path, "s1.jsonl", [
        {"type": "agent-name", "agentName": IMPLEMENTER},
        _user(3, "human"),
        _assistant(3, "a1", 1),
        _assistant(3, "a2", 3),
        _user(4, "peer"),
        _assistant(4, "a3", 300),
        _user(5, "task_notification"),
        _assistant(5, "a4", 2),
        _assistant(5, "zero", 0),
    ])
    _write(tmp_path, "s1/subagents/agent-x.jsonl", [_assistant(4, "sub", 400)])
    _write(tmp_path, "s2.jsonl", [
        {"type": "agent-name", "agentName": IMPLEMENTER},
        _user(6, "peer"),
        _assistant(6, "a5", 5),
    ])
    _write(tmp_path, "s3.jsonl", [
        {"type": "agent-name", "agentName": PLANNER},
        _user(4, "peer"),
        _assistant(4, "b1", 10),
        _assistant(4, "a3", 300),
        _user(7, "human"),
    ])
    _write(tmp_path, "s4.jsonl", [
        {"type": "custom-title", "customTitle": PRIVATE_TITLE},
        _user(4, "human"),
        _assistant(4, "c1", 1),
    ])
    return tmp_path


def _costs(root: Path, cut: Optional[int] = None) -> Dict[str, Any]:
    scan = tr.scan_transcripts(root, tr.Matcher([]), _epoch(9))
    return tr.seat_cost_data(scan, _epoch(9), None if cut is None else _epoch(cut), 8.0, tr.roster_seat_names())


def test_seat_cost_columns_equal_hand_values(seats: Path) -> None:
    """AC1: every column; both sessions of the seat add into one row; context is the turn's last message."""
    row = _costs(seats)["windows"]["window"]["seats"][IMPLEMENTER]
    assert row == {
        "turns": 4, "peer_turns": 2, "peer_share": 0.5,
        "tokens_median": (4444 + 5555) / 2, "tokens_mean": (4444 + 333300 + 2222 + 5555) / 4,
        "context_median": (3330 + 5550) / 2, "context_p90": 333000, "context_max": 333000,
        "over_threshold": 1, "over_share": 0.25,
        "main_tokens": 4444 + 333300 + 2222 + 5555, "subagent_tokens": 1111 * 400,
    }


def test_subagent_tokens_change_only_their_column(seats: Path) -> None:
    """A subagent's large context enters no turn or context number."""
    with_sub = _costs(seats)["windows"]["window"]["seats"][IMPLEMENTER]
    (seats / PROJECT / "s1" / "subagents" / "agent-x.jsonl").write_text("")
    without = _costs(seats)["windows"]["window"]["seats"][IMPLEMENTER]
    assert without.pop("subagent_tokens") == 0
    assert with_sub.pop("subagent_tokens") == 1111 * 400
    assert with_sub == without


def test_copied_message_and_empty_turn_are_not_counted(seats: Path) -> None:
    """One message id counts once; a turn with no assistant message is no turn."""
    row = _costs(seats)["windows"]["window"]["seats"][PLANNER]
    assert (row["turns"], row["main_tokens"], row["context_max"]) == (1, 11110, 11100)


def test_only_roster_seats_are_named(seats: Path) -> None:
    """A session outside the roster is one unnamed row, with its share stated."""
    data = _costs(seats)
    window = data["windows"]["window"]
    assert set(window["seats"]) == {IMPLEMENTER, PLANNER, tr.OTHER_SESSIONS}
    assert window["roster_seats_seen"] == 2
    total = window["all"]["main_tokens"] + window["all"]["subagent_tokens"]
    assert window["other_token_share"] == pytest.approx(1111 / total)
    text = "\n".join(tr.seat_cost_sections(data))
    assert PRIVATE_TITLE not in text + json.dumps(data)
    assert SENTINEL not in text + json.dumps(data)
    assert f"2 of the roster's {data['roster_seats']} seats had activity" in text


def test_roster_names_include_numbered_instances() -> None:
    """A second instance of a seat is its own roster name."""
    names, count = tr.roster_seat_names()
    assert names[IMPLEMENTER] == IMPLEMENTER
    assert names["rpg-implementer-2"] == "rpg-implementer-2"
    assert count > 0


def test_compare_splits_at_the_cut(seats: Path) -> None:
    """AC2: a turn ending exactly at the cut is in `after`."""
    data = _costs(seats, cut=4)
    before, after = data["windows"]["before"], data["windows"]["after"]
    assert before["seats"][IMPLEMENTER]["turns"] == 1
    assert before["seats"][IMPLEMENTER]["subagent_tokens"] == 0
    assert after["seats"][IMPLEMENTER]["turns"] == 3
    assert after["seats"][IMPLEMENTER]["subagent_tokens"] == 1111 * 400
    assert PLANNER not in before["seats"]
    text = "\n".join(tr.seat_cost_sections(data))
    assert f"| {IMPLEMENTER} | 1 / 3 | 0 / 2 | 0% / 67% |" in text
    assert f"| {PLANNER} | - / 1 |" in text


def test_json_file_holds_the_table_numbers(
    seats: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC3: the file reads back as the data the printed table was formatted from."""
    monkeypatch.setattr(tr, "fetch_pull_requests", lambda: pytest.fail("gh must not run"))
    pr_data = tmp_path / "prs.json"
    pr_data.write_text("[]")
    out = tmp_path / "costs.jsonl"
    code = tr.main(["--root", str(seats), "--until", _ts(9), "--days", "8", "--compare-at", _ts(4),
                    "--pr-data", str(pr_data), "--json", str(out)])
    assert code == 0
    assert len(out.read_text().splitlines()) == 1
    data = json.loads(out.read_text())
    assert data["cut"] == _epoch(4)
    assert data["windows"]["after"]["seats"][IMPLEMENTER]["turns"] == 3
    printed = capsys.readouterr().out
    assert "\n".join(tr.seat_cost_sections(data)) in printed


def test_compare_at_must_precede_the_window_end(seats: Path, tmp_path: Path) -> None:
    """A cut at or after --until is a usage error."""
    with pytest.raises(SystemExit):
        tr.main(["--root", str(seats), "--until", _ts(4), "--compare-at", _ts(5)])


# ---- TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS, steps 2b/2d: tokens by class, modelled cost, cost-weighted peer share

def _split_assistant(day: int, message_id: str, **counts: int) -> Dict[str, Any]:
    """An assistant line from token counts: fresh, cache_read, out, and the cache write as `five` + `hour` (the
    5m/1h split) or, with neither, as a `cache_write` total without the split."""
    five, hour = counts.get("five"), counts.get("hour", 0)
    usage: Dict[str, Any] = {"input_tokens": counts["fresh"], "cache_read_input_tokens": counts["cache_read"],
                             "output_tokens": counts["out"],
                             "cache_creation_input_tokens": counts.get("cache_write", 0) if five is None else five + hour}
    if five is not None:
        usage["cache_creation"] = {"ephemeral_5m_input_tokens": five, "ephemeral_1h_input_tokens": hour}
    return {"type": "assistant", "timestamp": _ts(day), "gitBranch": "main", "requestId": message_id,
            "message": {"id": message_id, "model": "claude-sonnet-5-6", "usage": usage,
                        "content": [{"type": "text", "text": SENTINEL}]}}


@pytest.fixture
def split_root(tmp_path: Path) -> Path:
    """Implementer: a peer turn with m1 (twice, one id) and m2 (no split), a human turn with m3.
    rpg-planner: a peer turn with m4, a human turn with m5."""
    m1 = _split_assistant(3, "m1", fresh=10, cache_read=1000, five=100, hour=50, out=20)
    _write(tmp_path, "i.jsonl", [
        {"type": "agent-name", "agentName": IMPLEMENTER},
        _user(3, "peer"), m1, dict(m1),
        _split_assistant(3, "m2", fresh=1, cache_read=10, out=1, cache_write=200),
        _user(4, "human"), _split_assistant(4, "m3", fresh=5, cache_read=500, five=40, hour=0, out=10),
    ])
    _write(tmp_path, "p.jsonl", [
        {"type": "agent-name", "agentName": "rpg-planner"},
        _user(3, "peer"), _split_assistant(3, "m4", fresh=2, cache_read=100, five=0, hour=60, out=4),
        _user(4, "human"), _split_assistant(4, "m5", fresh=3, cache_read=200, five=30, hour=0, out=8),
    ])
    return tmp_path


def _split(root: Path) -> Dict[str, Any]:
    scan = tr.scan_transcripts(root, tr.Matcher([]), _epoch(9))
    return tr.seat_cost_data(scan, _epoch(9), None, 8.0, tr.roster_seat_names())


def test_class_columns_count_each_message_once_and_leave_the_unsplit_alone(split_root: Path) -> None:
    """AC4: two lines of one message id count once; a message without the split is counted under no split, never estimated."""
    row = _split(split_root)["windows"]["window"]["split"]["seats"]["agent-working-implementer"]
    assert row["messages"] == 3
    assert (row["fresh_input"], row["cache_read"], row["output"]) == (16, 1510, 31)
    assert (row["cache_write_5m"], row["cache_write_1h"]) == (140, 50)
    assert row["no_split"] == 1 and row["no_split_share"] == 1 / 3
    assert row["cache_write_unsplit"] == 200  # shown on its own, in neither the 5m nor the 1h column


def test_modelled_cost_uses_the_prices_and_skips_the_unsplit_write(split_root: Path) -> None:
    """AC5: sonnet 2 / 2.5 / 4 / 0.1 / 10 USD per million; the no-split message adds its fresh, read and output only."""
    split = _split(split_root)["windows"]["window"]["split"]
    implementer = (20 + 250 + 200 + 100 + 200) + (2 + 1 + 10) + (10 + 100 + 50 + 100)
    planner = (4 + 240 + 10 + 40) + (6 + 75 + 20 + 80)
    assert split["seats"]["agent-working-implementer"]["modelled_cost"] == pytest.approx(implementer / 1e6)
    assert split["seats"]["rpg-planner"]["modelled_cost"] == pytest.approx(planner / 1e6)
    assert split["all"]["modelled_cost"] == pytest.approx((implementer + planner) / 1e6)


def test_prices_come_from_the_one_data_table(split_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC5: the prices are read from the data file; change one there and the cost follows, with no code edit."""
    opus = tr.price_of("claude-opus-5-6-20261001", tr.load_prices())
    assert opus is not None and [opus[name] for name in tr.SPLIT_CLASSES] == [4.0, 5.0, 8.0, 0.2, 20.0]
    ones = {"match": ["sonnet-5-6"], "fresh_input": 1, "cache_write_5m": 1, "cache_write_1h": 1, "cache_read": 1,
            "output": 1}
    table = tmp_path / "prices.json"
    table.write_text(json.dumps({"prices_usd_per_mtok": [ones]}))
    monkeypatch.setattr(tr, "PRICES_FILE", table)
    split = _split(split_root)["windows"]["window"]["split"]
    assert split["seats"]["rpg-planner"]["modelled_cost"] == pytest.approx(
        ((2 + 100 + 60 + 4) + (3 + 200 + 30 + 8)) / 1e6)
    table.write_text(json.dumps({"prices_usd_per_mtok": [{"match": "sonnet-5-6", "fresh_input": 1}]}))
    with pytest.raises(ValueError):
        tr.load_prices()


def test_two_models_cost_in_the_ratio_of_their_prices_and_an_unknown_one_is_named(tmp_path: Path) -> None:
    """AC2: equal tokens, Opus at twice Sonnet's prices; a model without a row is named and adds no cost."""
    for name, model in (("rpg-planner", "claude-opus-5-6"), ("rpg-implementer", "claude-sonnet-5-6"),
                        ("lead-planner", "claude-unknown-9")):
        row = _split_assistant(3, name, fresh=10, cache_read=1000, five=100, hour=50, out=20)
        row["message"]["model"] = model
        _write(tmp_path, f"{name}.jsonl", [{"type": "agent-name", "agentName": name}, _user(3, "human"), row])
    data = _split(tmp_path)
    seats = data["windows"]["window"]["split"]["seats"]
    assert seats["rpg-planner"]["modelled_cost"] == pytest.approx(2 * seats["rpg-implementer"]["modelled_cost"])
    assert seats["lead-planner"]["modelled_cost"] == 0
    assert data["unpriced"] == {"claude-unknown-9": 1180}
    assert "No price row for claude-unknown-9: 1,180 tokens" in "\n".join(tr.cost_split_sections(data))


def test_every_output_labels_the_cost_modelled(split_root: Path) -> None:
    """AC5: the printed tables call the cost modelled and say there is no billing source."""
    text = "\n".join(tr.cost_split_sections(_split(split_root)))
    assert "cost (modelled)" in text and "modelled figure: there is no billing source" in text
    assert "cost-weighted share (modelled)" in text


def test_peer_share_by_kind_is_weighted_by_modelled_cost(split_root: Path) -> None:
    """AC8: one peer and one user turn of different class mixes; the cost-weighted share differs from the turn share."""
    peer = _split(split_root)["windows"]["window"]["split"]["peer"]
    impl = peer["implementer"]
    assert (impl["turns"], impl["peer_turns"], impl["turn_share"]) == (2, 1, 0.5)
    assert impl["cost_share"] == pytest.approx((770 + 13) / (770 + 13 + 260))
    assert impl["no_split"] == 1
    for kind in ("coordination", "RPG seats"):
        row = peer[kind]
        assert (row["turns"], row["peer_turns"], row["turn_share"]) == (2, 1, 0.5)
        assert row["cost_share"] == pytest.approx(294 / (294 + 181))


def test_split_data_reaches_the_json_and_the_printed_report(
    split_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The split table is in `--json` and in the printed report, with the modelled label."""
    monkeypatch.setattr(tr, "fetch_pull_requests", lambda: pytest.fail("gh must not run"))
    pr_data = tmp_path / "prs.json"
    pr_data.write_text("[]")
    out = tmp_path / "costs.jsonl"
    assert tr.main(["--root", str(split_root), "--until", _ts(9), "--days", "8", "--pr-data", str(pr_data), "--json", str(out)]) == 0
    data = json.loads(out.read_text())
    sonnet = tr.price_of("claude-sonnet-5-6", data["prices"])
    assert sonnet is not None and sonnet["output"] == 10.0
    assert data["windows"]["window"]["split"]["all"]["messages"] == 5
    printed = capsys.readouterr().out
    assert "\n".join(tr.cost_split_sections(data)) in printed
    assert SENTINEL not in printed

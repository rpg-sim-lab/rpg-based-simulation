"""TCK-20261217-CONTEXT-PILOT: the pilot seats' context lines and the PreCompact note check."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.usefixtures("git_shard_rows")

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402
from tools.sessions import context_size as cs  # noqa: E402
from tools.sessions import guard, seat_hook  # noqa: E402
from tools.sessions.headless_runs import MARKER  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions import seat_notes as sn  # noqa: E402
from tools.sessions.roster import handover_rel, load_roster  # noqa: E402

PILOT = "testing-implementer"
TRIAL_SEATS = ("rpg-planner", "lead-planner-u24")


def _git(root: Path, *args: str, when: int | None = None) -> str:
    env = dict(os.environ)
    if when is not None:
        env["GIT_COMMITTER_DATE"] = env["GIT_AUTHOR_DATE"] = f"@{when} +0000"
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *args],
                          cwd=root, check=True, capture_output=True, text=True, env=env).stdout.strip()


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.delenv(cs.PILOT_WINDOW_ENV, raising=False)
    monkeypatch.delenv(MARKER, raising=False)
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    return root


def _seated(monkeypatch: pytest.MonkeyPatch, seat: str | None) -> None:
    monkeypatch.setattr(guard, "find_session_instance", lambda _root, _sid: seat)


def _transcript(repo: Path, rows: list[dict[str, Any]]) -> Path:
    path = repo / "t.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def _usage(context: int) -> dict[str, Any]:
    return {"type": "assistant", "message": {"usage": {"input_tokens": context}}}


def _say(repo: Path, context: int) -> str | None:
    payload = {"session_id": "s-1", "cwd": str(repo), "hook_event_name": "PostToolUse",
               "transcript_path": str(_transcript(repo, [_usage(context)]))}
    return cs.context_warning(payload)


def _kind(line: str | None) -> str | None:
    if line is None:
        return None
    for key, kind in (("handover note", "note"), ("carry on", "carry"), ("reset at your", "reset")):
        if key in line:
            return kind
    raise AssertionError(line)


@pytest.mark.parametrize(("window", "reads", "expected"), [
    (True, [224_999, 225_000, 230_000, 250_000, 274_999, 275_000, 280_000], [None, "note", None, "carry", None, "reset", None]),
    (True, [276_000, 277_000, 260_000, 275_000], ["reset", None, None, "reset"]),
    (True, [225_000, 250_000, 100_000, 225_000, 250_000], ["note", "carry", None, "note", "carry"]),
    (False, [225_000, 250_000, 275_000], ["note", "reset", None]),
])
def test_pilot_lines(repo: Path, monkeypatch: pytest.MonkeyPatch, window: bool, reads: list[int],
                     expected: list[str | None]) -> None:
    _seated(monkeypatch, PILOT)
    if window:
        monkeypatch.setenv(cs.PILOT_WINDOW_ENV, str(cs.PILOT_AUTOCOMPACT_WINDOW))
    assert [_kind(_say(repo, context)) for context in reads] == expected


@pytest.mark.parametrize(("window", "ending"), [
    (True, "; compaction follows by itself near 250k; do not ask for /clear"),
    (False, "; compaction or reset follows at 250k"),
])
def test_the_note_line_announces_a_reset_only_without_the_window(repo: Path, monkeypatch: pytest.MonkeyPatch, window: bool,
                                                                 ending: str) -> None:
    """A seat that compacts by itself must not read the line as a reason to ask the owner for /clear."""
    _seated(monkeypatch, PILOT)
    if window:
        monkeypatch.setenv(cs.PILOT_WINDOW_ENV, str(cs.PILOT_AUTOCOMPACT_WINDOW))
    line = _say(repo, 226_000)
    assert line is not None and line.endswith(ending)
    assert ("reset" in line) == (not window)


def test_a_session_without_a_seat_gets_only_the_reset_line(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Also with the window's value inherited from the seat that started it."""
    _seated(monkeypatch, None)
    monkeypatch.setenv(cs.PILOT_WINDOW_ENV, "283000")
    assert [_kind(_say(repo, c)) for c in (225_000, 250_000, 276_000)] == [None, "reset", None]


@pytest.mark.parametrize("seat", ["rpg-implementer-4", "rpg-designer-ubuntu", "a-seat-of-tomorrow"])
def test_every_seat_gets_the_window_lines(repo: Path, monkeypatch: pytest.MonkeyPatch, seat: str) -> None:
    """No list names them (rpg-private#2 8302005420)."""
    _seated(monkeypatch, seat)
    monkeypatch.setenv(cs.PILOT_WINDOW_ENV, "283000")
    assert [_kind(_say(repo, c)) for c in (225_000, 250_000, 276_000)] == ["note", "carry", "reset"]


@pytest.fixture()
def trial_seats(monkeypatch: pytest.MonkeyPatch) -> None:
    """The smaller window has no seat now; these tests put the two trial seats back on its list."""
    monkeypatch.setattr(cs, "SMALL_WINDOW_SEATS", TRIAL_SEATS)


@pytest.mark.parametrize("seat", TRIAL_SEATS)
def test_no_seat_has_the_smaller_window(repo: Path, monkeypatch: pytest.MonkeyPatch, seat: str) -> None:
    """Both former trial seats get the normal window and the normal lines, also with the old value still set."""
    assert cs.SMALL_WINDOW_SEATS == () and cs.autocompact_window(seat) == 283_000
    _seated(monkeypatch, seat)
    monkeypatch.setenv(cs.PILOT_WINDOW_ENV, "213000")
    assert [_kind(_say(repo, c)) for c in (140_000, 205_000, 225_000, 250_000, 276_000)] == [None, None, "note", "carry", "reset"]


@pytest.mark.usefixtures("trial_seats")
@pytest.mark.parametrize("seat", TRIAL_SEATS)
@pytest.mark.parametrize(("reads", "expected"), [
    ([139_999, 140_000, 150_000, 180_000, 204_999, 205_000, 210_000], [None, "note", None, "carry", None, "reset", None]),
    ([206_000, 207_000, 190_000, 205_000], ["reset", None, None, "reset"]),
    ([140_000, 180_000, 100_000, 140_000, 180_000], ["note", "carry", None, "note", "carry"]),
])
def test_trial_seat_lines(repo: Path, monkeypatch: pytest.MonkeyPatch, seat: str, reads: list[int],
                          expected: list[str | None]) -> None:
    """A trial seat with the smaller window: the three lines at 140k, 180k and 205k, once per crossing."""
    _seated(monkeypatch, seat)
    monkeypatch.setenv(cs.PILOT_WINDOW_ENV, "213000")
    assert cs.autocompact_window(seat) == 213_000
    assert [_kind(_say(repo, context)) for context in reads] == expected


@pytest.mark.usefixtures("trial_seats")
def test_a_trial_seats_note_line_and_row_carry_the_smaller_limit(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The texts and the `context_over` row name the chosen thresholds."""
    _seated(monkeypatch, "rpg-planner")
    monkeypatch.setenv(cs.PILOT_WINDOW_ENV, "213000")
    line = _say(repo, 141_000)
    assert line is not None and ">= 140k" in line
    assert line.endswith("; compaction follows by itself near 180k; do not ask for /clear")
    _say(repo, 181_000)
    (path,) = (repo / AGENT_MONITORING / "data").glob("*/*.context_over.jsonl")
    assert [json.loads(row)["limit"] for row in path.read_text().splitlines()] == [180_000]


@pytest.mark.usefixtures("trial_seats")
@pytest.mark.parametrize(("seat", "window", "expected"), [
    ("rpg-planner", "283000", [None, None, "note", "carry", "reset"]),
    ("lead-planner-u24", None, [None, None, "note", "reset", None]),
    ("rpg-planner", "not a number", [None, None, "note", "carry", "reset"]),
    (PILOT, "213000", [None, None, "note", "carry", "reset"]),
    ("rpg-implementer-4", "213000", [None, None, "note", "carry", "reset"]),
    (None, "213000", [None, None, None, "reset", None]),
])
def test_only_a_trial_seat_with_the_smaller_window_gets_the_smaller_lines(
        repo: Path, monkeypatch: pytest.MonkeyPatch, seat: str | None, window: str | None,
        expected: list[str | None]) -> None:
    """Neither the inherited value alone nor a trial seat alone changes the lines."""
    _seated(monkeypatch, seat)
    if window is not None:
        monkeypatch.setenv(cs.PILOT_WINDOW_ENV, window)
    assert [_kind(_say(repo, c)) for c in (140_000, 205_000, 225_000, 250_000, 276_000)] == expected


def test_the_transcript_is_read_once_per_call(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _seated(monkeypatch, PILOT)
    calls, real = [], cs.last_context
    monkeypatch.setattr(cs, "last_context", lambda *a, **k: calls.append(1) or real(*a, **k))
    _say(repo, 250_000)
    assert calls == [1]


# ---- the PreCompact check ----------------------------------------------------------------------

NOTE = "# Handover\nReconciled against: main abc, rules_in_force 2026-01-01\n\n## NOW\n- item: next\n"
EPOCH = 1_800_000_000


def _note(repo: Path, text: str = NOTE, mtime: int = EPOCH) -> Path:
    path = repo / "note.md"
    path.write_text(text, encoding="utf-8")
    os.utime(path, (mtime, mtime))
    return path


@pytest.mark.parametrize(("text", "activity", "state", "reason"), [
    (NOTE, None, "current", None),
    (NOTE, EPOCH + 600, "current", None),
    (NOTE, EPOCH + 601, "stale", "older than your last commit or dispatch"),
    ("## NOW\n- item\n", None, "stale", "no `Reconciled against:` line"),
    (NOTE.replace("- item: next\n", "## NEXT\n- later\n"), None, "stale", "no `## NOW` heading with an item"),
])
def test_precompact_state(repo: Path, text: str, activity: float | None, state: str, reason: str | None) -> None:
    got, reasons = sn.precompact_state(_note(repo, text), None, repo, activity)
    assert got == state
    assert reasons == [] if reason is None else [r for r in reasons if reason in r] == reasons and reasons


def test_a_missing_note(repo: Path) -> None:
    assert sn.precompact_state(repo / "none.md", None, repo, None)[0] == "missing"


def test_a_merged_commit_is_not_own_activity(repo: Path) -> None:
    _git(repo, "commit", "-q", "--allow-empty", "-m", "own", when=EPOCH)
    _git(repo, "checkout", "-q", "-b", "other")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "theirs", when=EPOCH + 5000)
    _git(repo, "checkout", "-q", "-")
    assert sn.last_activity(repo, None) is not None
    before = sn.last_activity(repo, None)
    _git(repo, "merge", "-q", "--ff-only", "other")
    assert sn.last_activity(repo, None) == before


def _sent(kind: str, at: int, name: str = "SendMessage") -> dict[str, Any]:
    return {"type": "assistant", "timestamp": datetime.fromtimestamp(at, timezone.utc).isoformat(),
            "message": {"content": [{"type": "tool_use", "name": name, "input": {"message": f"Do X.\ntype: {kind}\n"}}]}}


@pytest.mark.parametrize(("message", "counts"), [
    ("Dispatch (hotfix): fix X", True), ("dispatch from testing-planner: do Y", True), ("**Handoff**: the plan", True),
    ("REQUEST: rerun", True), ("Do X.\ntype: request\n", True), ("fyi: dispatch done", False), ("dispatched it", False),
    ("testing-planner DISPATCH: kit 3", True), ("testing-planner dispatch (queued): TCK-X", True),
    ("testing-planner, work: #1204 is merged", True), ("testing-planner: TCK-X is dispatched to testing", False),
    ("testing-planner fyi: #1171 merged", False), ("testing-planner correction to the CI-skip dispatch", False),
])
def test_which_sent_messages_are_dispatches(message: str, counts: bool) -> None:
    assert bool(sn._DISPATCH.search(message)) is counts


def test_only_a_sent_request_or_handoff_counts(repo: Path) -> None:
    received = {"type": "user", "timestamp": "2027-01-01T00:00:00Z", "message": {"content": "type: request \"SendMessage\""}}
    path = _transcript(repo, [_sent("request", EPOCH), _sent("handoff", EPOCH + 10), _sent("fyi", EPOCH + 20), received])
    assert sn.last_activity(repo, str(path)) == EPOCH + 10


# ---- the hook ----------------------------------------------------------------------------------


def _precompact(repo: Path) -> dict[str, Any]:
    return {"hook_event_name": "PreCompact", "trigger": "auto", "session_id": "s-1", "cwd": str(repo),
            "transcript_path": str(_transcript(repo, [_usage(1)]))}


def _rows(repo: Path) -> list[dict[str, Any]]:
    files = sorted((repo / AGENT_MONITORING / "data").glob("*/*.precompact.jsonl"))
    return [json.loads(line) for path in files for line in path.read_text().splitlines()]


def _seat_note(repo: Path, text: str | None) -> None:
    role = next(r for r in load_roster().roles if r.role == PILOT)
    path = repo / handover_rel(role, PILOT)
    path.parent.mkdir(parents=True, exist_ok=True)
    if text is not None:
        path.write_text(text, encoding="utf-8")


@pytest.mark.parametrize(("text", "state"), [(NOTE, "current"), ("no line\n", "stale"), (None, "missing")])
def test_the_hook_prints_plain_text_exits_zero_and_writes_a_row(
        repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], text: str | None,
        state: str) -> None:
    _seated(monkeypatch, PILOT)
    _seat_note(repo, text)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_precompact(repo))))
    assert seat_hook.main() == 0
    out = capsys.readouterr().out
    assert out.startswith("Keep in the summary:") and len(out) <= sn.PRECOMPACT_TEXT_CAP + 1
    assert ("update it before any other step" in out) is (state != "current")
    (row,) = _rows(repo)
    assert (row["seat"], row["trigger"], row["state"]) == (PILOT, "auto", state)


def test_a_broken_check_still_steers(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _seated(monkeypatch, PILOT)
    monkeypatch.setattr(sn, "precompact_state", lambda *_: 1 / 0)
    assert seat_hook.run(_precompact(repo)).startswith("Keep in the summary:")
    assert _rows(repo)[0]["state"] == "unknown"


def test_a_failed_row_write_is_ignored(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _seated(monkeypatch, PILOT)
    (repo / "agent-working").write_text("a file where the directory would be")
    assert seat_hook.run(_precompact(repo)).startswith("Keep in the summary:")


def test_a_session_without_a_seat_and_subagents_are_silent(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for seat in (None, "a-name-outside-the-roster"):
        _seated(monkeypatch, seat)
        assert seat_hook.run(_precompact(repo)) is None
    _seated(monkeypatch, PILOT)
    assert seat_hook.run({**_precompact(repo), "agent_id": "a"}) is None
    assert _rows(repo) == []


def _bind(repo: Path, seat: str) -> None:
    st.append_binding(st.state_root(str(repo)), st.Binding(
        session_id="s-1", role=seat, source="startup", worktree=str(repo), branch="b", transcript_path="",
        process=None, manifest_digest="d", ts="2026-12-23T00:00:00Z"))


@pytest.mark.parametrize("seat", ["rpg-planner", "testing-implementer-2", "rpg-implementer-4", "agent-working-designer-u24", "hud-designer"])
def test_a_bound_seat_gets_the_note_line_once(repo: Path, seat: str) -> None:
    """The real binding lookup, for a role and for a numbered instance."""
    _bind(repo, seat)
    assert [_kind(_say(repo, context)) for context in (225_000, 230_000)] == ["note", None]


@pytest.mark.parametrize("seat", [PILOT, "rpg-implementer-ubuntu-2", "rpg-planner", "lead-planner-u24", "agent-working-designer-u24"])
def test_the_hook_process_steers_a_bound_seat(repo: Path, seat: str) -> None:
    """The real script, the real binding lookup: a numbered instance gets its own note path and one row."""
    _bind(repo, seat)
    result = subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "sessions" / "seat_hook.py")],
                            input=json.dumps(_precompact(repo)), cwd=repo, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert f"handover note path (.claude/handover/{seat}.md)" in result.stdout
    assert [row["seat"] for row in _rows(repo)] == [seat]


@pytest.mark.parametrize("worker", [True, False])
def test_a_headless_worker_gets_no_line_but_its_row(repo: Path, monkeypatch: pytest.MonkeyPatch, worker: bool) -> None:
    """A worker has no note to update, no reset and no next ticket; a seat with the same reads gets every line."""
    _seated(monkeypatch, PILOT)
    monkeypatch.setenv(cs.PILOT_WINDOW_ENV, "283000")  # a worker inherits it from its planner
    if worker:
        monkeypatch.setenv(MARKER, "r1")
    said = []
    for context in (225_000, 250_000, 275_000):
        payload = {"session_id": "s-1", "cwd": str(repo), "hook_event_name": "PostToolUse",
                   "transcript_path": str(_transcript(repo, [_usage(context)]))}
        said.append(seat_hook.run(payload) is not None)
    said.append(seat_hook.run(_precompact(repo)) is not None)
    assert said == [not worker] * 4
    files = sorted((repo / AGENT_MONITORING / "data").glob("*/*.context_over.jsonl"))
    (row,) = [json.loads(line) for path in files for line in path.read_text().splitlines()]
    assert (row["session_role"], row["context"]) == (PILOT, 250_000)
    assert len(_rows(repo)) == (0 if worker else 1)


@pytest.mark.parametrize("worker", [True, False])
def test_a_compacted_headless_worker_gets_no_owner_rules(monkeypatch: pytest.MonkeyPatch, worker: bool) -> None:
    if worker:
        monkeypatch.setenv(MARKER, "r1")
    else:
        monkeypatch.delenv(MARKER, raising=False)
    payload = {"hook_event_name": "SessionStart", "source": "compact", "session_id": "s-1", "cwd": str(REPO_ROOT)}
    assert (seat_hook.run(payload) is None) is worker

"""TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING: the per-seat context reader, its CLI and the hook."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.agent_working_paths import AGENT_MONITORING, TICKETS  # noqa: E402
from tools.sessions import context_size as cs  # noqa: E402
from tools.sessions import seat_hook  # noqa: E402
from tools.sessions import state as st  # noqa: E402

LIMIT = 250_000
TEXT = "context 250000 >= 250k: reset at your next non-critical stop; take no new step or task before it"
pytestmark = pytest.mark.usefixtures("git_shard_rows")


def _assistant(context: int, output: int = 999_999, **extra: Any) -> dict[str, Any]:
    """A request whose context is `context`, split over the three counted fields."""
    usage = {"input_tokens": 3, "cache_creation_input_tokens": 7, "cache_read_input_tokens": context - 10, "output_tokens": output}
    if not context:
        usage = dict.fromkeys(usage, 0)
    return {"type": "assistant", "message": {"usage": usage}, **extra}


def _name(name: str) -> dict[str, str]:
    return {"type": "custom-title", "customTitle": name}


def _write(path: Path, rows: list[Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(row if isinstance(row, str) else json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


# ---- AC1: the number ---------------------------------------------------------------------------


def test_owner_formula_ignores_output_sidechain_and_zero_usage_rows(tmp_path: Path) -> None:
    """The number is the last main-chain request's input plus both cache fields."""
    path = _write(tmp_path / "s.jsonl", [_name("seat-a"), _assistant(1000), _assistant(2000),
                                         _assistant(900_000, isSidechain=True), _assistant(0), "not json\n"])
    assert cs.last_context(path) == ("seat-a", 2000)


def test_usage_and_name_behind_more_than_one_tail_window_are_found(tmp_path: Path) -> None:
    """The tail read widens until it finds both."""
    big = {"type": "user", "message": {"content": "x" * (3 * cs.TAIL_BYTES)}}
    path = _write(tmp_path / "s.jsonl", [_name("seat-a"), _assistant(5000), big])
    assert cs.last_context(path) == ("seat-a", 5000)


def test_a_file_without_usage_has_no_number(tmp_path: Path) -> None:
    """No usage row, no number."""
    assert cs.last_context(_write(tmp_path / "s.jsonl", [_name("seat-a")])) == ("seat-a", None)


def test_one_row_per_name_newest_transcript_and_no_subagent_files(tmp_path: Path) -> None:
    """A seat is its newest transcript in this repository's projects."""
    project = tmp_path / "x-rpg-based-simulation"
    old = _write(project / "old.jsonl", [_name("seat-a"), _assistant(400_000)])
    _write(project / "new.jsonl", [_name("seat-a"), _assistant(1000)])
    _write(project / "unnamed0123456.jsonl", [_assistant(2000)])
    _write(project / "new" / "subagents" / "agent-1.jsonl", [_name("seat-b"), _assistant(900_000)])
    _write(tmp_path / "other-project" / "o.jsonl", [_name("seat-c"), _assistant(900_000)])
    stale = _write(project / "stale.jsonl", [_name("seat-d"), _assistant(900_000)])
    now = time.time()
    os.utime(old, (now - 3600, now - 3600))
    os.utime(stale, (now - 30 * 3600, now - 30 * 3600))
    assert [(r["name"], r["context"]) for r in cs.seat_rows(tmp_path, 24)] == [("unnamed0", 2000), ("seat-a", 1000)]


# ---- AC4: the CLI ------------------------------------------------------------------------------


def test_cli_over_lists_exactly_the_over_seats(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`--over` and `--name` report the right seats."""
    project = tmp_path / "x-rpg-based-simulation"
    _write(project / "a.jsonl", [_name("over-seat"), _assistant(LIMIT)])
    _write(project / "b.jsonl", [_name("under-seat"), _assistant(LIMIT - 1)])
    assert cs.main(["--root", str(tmp_path), "--over", "--json"]) == 0
    seats = json.loads(capsys.readouterr().out)["seats"]
    assert [(s["name"], s["context"], s["over"]) for s in seats] == [("over-seat", LIMIT, True)]
    assert cs.main(["--root", str(tmp_path), "--name", "under-seat"]) == 0
    out = capsys.readouterr().out
    assert "249,999" in out and "OVER" not in out and "over-seat" not in out


# ---- AC2, AC3: the hook ------------------------------------------------------------------------


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """A git repository of its own, so the marker and the row land in the test's tree."""
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def _payload(repo: Path, context: int, **extra: Any) -> dict[str, Any]:
    transcript = _write(repo / "t.jsonl", [_name("seat-a"), _assistant(context)])
    return {"session_id": "s-1", "transcript_path": str(transcript), "cwd": str(repo),
            "hook_event_name": "PostToolUse", **extra}


def _rows(repo: Path) -> list[dict[str, Any]]:
    files = sorted((repo / AGENT_MONITORING / "data").glob(f"*/*.{cs.ROWS_FILE}"))
    return [json.loads(line) for path in files for line in path.read_text().splitlines()]


def test_warns_once_per_crossing_and_rearms_below_the_limit(repo: Path) -> None:
    """One warning and one row per crossing."""
    assert seat_hook.run(_payload(repo, LIMIT - 1)) is None
    assert _rows(repo) == []
    out = seat_hook.run(_payload(repo, LIMIT))
    assert out == {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": TEXT}}
    assert seat_hook.run(_payload(repo, LIMIT)) is None
    (row,) = _rows(repo)
    assert set(row) == {"ts", "session_id", "session_role", "context", "limit", "event"}
    assert (row["session_id"], row["session_role"], row["context"], row["limit"], row["event"]) == (
        "s-1", None, LIMIT, LIMIT, "PostToolUse")
    assert seat_hook.run(_payload(repo, LIMIT - 1)) is None
    assert seat_hook.run(_payload(repo, LIMIT, hook_event_name="UserPromptSubmit"))["hookSpecificOutput"][
        "hookEventName"] == "UserPromptSubmit"
    assert len(_rows(repo)) == 2


@pytest.mark.parametrize("change", [
    {"agent_id": "sub-1"}, {"hook_event_name": "Stop"},
    {"transcript_path": "/nonexistent/t.jsonl"}, {"transcript_path": None}, {"session_id": ""},
])
def test_silent_and_writes_nothing(repo: Path, change: dict[str, Any]) -> None:
    """Subagents, other events and unusable payloads are ignored."""
    assert seat_hook.run({**_payload(repo, LIMIT), **change}) is None
    assert _rows(repo) == []


def test_unwritable_shard_still_warns_and_raises_nothing(repo: Path) -> None:
    """A failed row write does not cost the warning."""
    (repo / "agent-working").write_text("a file where the directory would be")
    assert seat_hook.run(_payload(repo, LIMIT))["hookSpecificOutput"]["additionalContext"] == TEXT


def test_a_failed_check_import_exits_zero_with_no_output(
        repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """The script itself fails open; the settings wrapper is not what keeps it quiet."""
    monkeypatch.setitem(sys.modules, "tools.sessions.context_size", None)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_payload(repo, LIMIT))))
    assert seat_hook.main() == 0
    assert capsys.readouterr().out == ""


def test_a_session_id_with_slashes_stays_inside_the_marker_directory(repo: Path) -> None:
    """The id is reduced to safe characters before it names a file."""
    assert seat_hook.run(_payload(repo, LIMIT, session_id="a/b/../c")) is not None
    assert (st.state_root(str(repo)) / cs.MARKER_DIR / "abc").is_file()
    assert [row["session_id"] for row in _rows(repo)] == ["abc"]


def _plan_command() -> str:
    """The settings.json command as the ticket gives it to the owner."""
    ticket_id = "TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING"
    (ticket,) = [p for p in Path(REPO_ROOT / TICKETS).glob(f"**/{ticket_id}.md")]
    block = ticket.read_text().split("```json\n", 1)[1].split("\n```", 1)[0]
    settings = json.loads("{" + block + "}")
    (command,) = {hook["command"] for groups in settings.values() for group in groups for hook in group["hooks"]}
    assert set(settings) == {"UserPromptSubmit", "PostToolUse"}
    return command


@pytest.mark.parametrize("stdin", ["", "garbage", "[1]", "{}"])
def test_bad_stdin_exits_zero_with_no_output(stdin: str) -> None:
    """The hook never fails a tool call."""
    result = subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "sessions" / "seat_hook.py")],
                            input=stdin, capture_output=True, text=True)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_the_owner_settings_command_runs_as_written(repo: Path) -> None:
    """The ticket's settings command works from the repository root."""
    result = subprocess.run(["bash", "-c", _plan_command()], cwd=REPO_ROOT, input=json.dumps(_payload(repo, LIMIT)),
                            capture_output=True, text=True)
    assert result.returncode == 0
    assert json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"] == TEXT

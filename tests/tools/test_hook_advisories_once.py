"""Advisories print once per session until their value changes (TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REAL_ROOT = Path(__file__).resolve().parents[2]
if str(REAL_ROOT) not in sys.path:
    sys.path.insert(0, str(REAL_ROOT))

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402
from tools.sessions import advisory_once as ao  # noqa: E402
from tools.sessions import disk_warning as dw  # noqa: E402

BACKGROUND_GUARD = REAL_ROOT / "tools" / "agent-monitoring" / "subagent_stop_background_guard.py"
RETRO_HOOK = REAL_ROOT / "tools" / "agent-monitoring" / "retro_nudge_hook.py"


def _emit(tmp_path: Path, value: object, session: str = "s1", advisory: str = "disk-headroom") -> bool:
    return ao.emit_once(advisory, value, session, now=1000.0,
                        where=ao.Locations(tmp_path / "state", tmp_path / "tools.jsonl"))


def _rows(tmp_path: Path) -> list[dict]:
    return [json.loads(line) for line in (tmp_path / "tools.jsonl").read_text().splitlines()]


def test_same_value_in_the_same_session_prints_once(tmp_path: Path) -> None:
    """Same value in the same session prints once."""
    assert [_emit(tmp_path, 7) for _ in range(3)] == [True, False, False]


def test_a_changed_value_prints_again_and_the_old_value_is_not_remembered(tmp_path: Path) -> None:
    """A changed value prints again and the old value is not remembered."""
    assert [_emit(tmp_path, v) for v in (7, 6, 6, 7)] == [True, True, False, True]


def test_a_new_session_prints_again(tmp_path: Path) -> None:
    """A new session prints again."""
    assert _emit(tmp_path, 7, "s1") is True
    assert _emit(tmp_path, 7, "s2") is True
    assert _emit(tmp_path, 7, "s1") is False


def test_another_sessions_sentinel_never_suppresses(tmp_path: Path) -> None:
    """Another sessions sentinel never suppresses."""
    assert _emit(tmp_path, 7, "other") is True
    assert _emit(tmp_path, 7, "mine") is True


def test_advisories_are_tracked_separately(tmp_path: Path) -> None:
    """Advisories are tracked separately."""
    assert _emit(tmp_path, 7, advisory="disk-headroom") is True
    assert _emit(tmp_path, 7, advisory="close-week") is True
    assert _emit(tmp_path, 7, advisory="close-week") is False


def test_a_sentinel_error_fails_open(tmp_path: Path) -> None:
    """A sentinel error fails open."""
    blocker = tmp_path / "state"
    blocker.write_text("a file where the directory should be")
    assert _emit(tmp_path, 7) is True
    assert _emit(tmp_path, 7) is True


def test_a_corrupt_sentinel_prints_and_is_repaired(tmp_path: Path) -> None:
    """A corrupt sentinel prints and is repaired."""
    state = tmp_path / "state"
    state.mkdir()
    (state / "s1.disk-headroom.json").write_text("{not json")
    assert _emit(tmp_path, 7) is True
    assert _emit(tmp_path, 7) is False


def test_only_a_print_adds_a_row_and_it_counts_the_suppressed_calls(tmp_path: Path) -> None:
    """Only a print adds a row and it counts the suppressed calls."""
    for value in (7, 7, 7, 6, 6, 5):
        _emit(tmp_path, value)
    rows = _rows(tmp_path)
    assert [(r["tool"], r["status"], r["advisory_value"], r["suppressed_since_last"], r["session_id"]) for r in rows] == [
        ("advisory:disk-headroom", "emitted", "7", 0, "s1"),
        ("advisory:disk-headroom", "emitted", "6", 2, "s1"),
        ("advisory:disk-headroom", "emitted", "5", 1, "s1"),
    ]
    assert rows[0]["ts"] == "1970-01-01T00:16:40Z"


def test_a_long_value_is_compared_whole_and_stored_short(tmp_path: Path) -> None:
    """A long value is compared whole and stored short."""
    first, second = "x" * 200 + "a", "x" * 200 + "b"
    assert [_emit(tmp_path, v) for v in (first, first, second)] == [True, False, True]
    assert [r["advisory_value"] for r in _rows(tmp_path)] == ["x" * ao.VALUE_CHARS] * 2


def test_two_advisories_do_not_share_a_sentinel_file(tmp_path: Path) -> None:
    """Two advisories do not share a sentinel file."""
    _emit(tmp_path, 7, advisory="disk-headroom")
    _emit(tmp_path, 7, advisory="close-week")
    assert sorted(p.name for p in (tmp_path / "state").iterdir()) == ["s1.close-week.json", "s1.disk-headroom.json"]


def test_a_counter_error_does_not_change_the_decision(tmp_path: Path) -> None:
    """A counter error does not change the decision."""
    (tmp_path / "tools.jsonl").mkdir()
    assert _emit(tmp_path, 7) is True
    assert _emit(tmp_path, 7) is False


def test_stale_sentinels_of_other_sessions_are_swept(tmp_path: Path) -> None:
    """Stale sentinels of other sessions are swept."""
    state = tmp_path / "state"
    state.mkdir()
    old = state / "old.json"
    old.write_text("{}")
    fresh = state / "fresh.json"
    fresh.write_text("{}")
    now = 2.0 * ao.STALE_SECONDS  # the sweep compares mtime with `now`, so both are set from it
    os.utime(old, (now - ao.STALE_SECONDS - 1,) * 2)
    os.utime(fresh, (now - ao.STALE_SECONDS + 1,) * 2)
    ao.emit_once("disk-headroom", 7, "s1", now=now, where=ao.Locations(state, tmp_path / "tools.jsonl"))
    assert not old.exists() and fresh.exists()


def test_disk_line_value_is_whole_free_gb() -> None:
    """Disk line value is whole free gb."""
    assert dw.line_value(dw._line(int(6.8 * 1024**3), 10 * 1024**3)) == "6"
    assert dw.line_value("something else") == "something else"


def _run_retro_hook(cwd: Path, payload: dict) -> str:
    out = subprocess.run([sys.executable, str(RETRO_HOOK)], input=json.dumps(payload), cwd=str(cwd),
                         capture_output=True, text=True, timeout=20)
    assert out.returncode == 0
    return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"] if out.stdout.strip() else ""


def test_close_week_nag_prints_once_per_session_and_again_for_a_new_session(tmp_path: Path) -> None:
    """Close week nag prints once per session and again for a new session."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    week = tmp_path / AGENT_MONITORING / "data" / "2020-W01"
    week.mkdir(parents=True)
    (week / "branch-x.runs.jsonl").write_text("")
    payload = {"tool_name": "Read", "tool_input": {}, "cwd": str(tmp_path)}

    first = _run_retro_hook(tmp_path, {**payload, "session_id": "sess-a"})
    again = _run_retro_hook(tmp_path, {**payload, "session_id": "sess-a"})
    other = _run_retro_hook(tmp_path, {**payload, "session_id": "sess-b"})

    assert "agent-monitoring-close-week" in first
    assert again == ""
    assert "agent-monitoring-close-week" in other


def test_a_blocking_hook_is_byte_identical_on_every_call(tmp_path: Path) -> None:
    """A blocking hook is byte identical on every call."""
    payload = {"session_id": "sess-guard", "hook_event_name": "SubagentStop", "agent_id": "a1", "stop_hook_active": False,
               "background_tasks": [{"id": "b1", "type": "shell", "status": "running", "description": "pytest sweep",
                                     "command": "pytest tests/tools/ -q"}]}
    runs = [subprocess.run([sys.executable, str(BACKGROUND_GUARD)], input=json.dumps(payload), cwd=str(tmp_path),
                           capture_output=True, text=True, timeout=10) for _ in range(3)]
    assert [r.returncode for r in runs] == [2, 2, 2]
    assert len({r.stdout for r in runs}) == 1
    assert json.loads(runs[0].stdout)["decision"] == "block"
    assert "pytest sweep" in runs[0].stdout
    assert list(tmp_path.iterdir()) == []

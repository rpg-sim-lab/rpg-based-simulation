"""The compact reconcile line (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS, AC4) and, for a seat with the
compaction window, the note check after the compaction (TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402
from tools.sessions import guard, seat_notes  # noqa: E402
from tools.sessions import session_start_hook as hook  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions.roster import load_roster  # noqa: E402

WINDOW_SEAT = "testing-implementer"
NOTE = "# Handover\nReconciled against: main abc, rules_in_force 2026-01-01\n\n## NOW\n- item: next\n"
EPOCH = 1_800_000_000
OLDER = "older than your last commit or dispatch"


def _commit(repo: Path, when: int) -> None:
    env = {**os.environ, "GIT_COMMITTER_DATE": f"@{when} +0000", "GIT_AUTHOR_DATE": f"@{when} +0000"}
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", "commit", "-q",
                    "--allow-empty", "-m", "own"], cwd=repo, check=True, env=env)


def _dispatch(when: int) -> dict[str, Any]:
    block = {"type": "tool_use", "name": "SendMessage", "input": {"message": "Dispatch (hotfix): fix X"}}
    return {"type": "assistant", "timestamp": datetime.fromtimestamp(when, timezone.utc).isoformat(),
            "message": {"content": [block]}}


def _append(repo: Path, *rows: dict[str, Any]) -> None:
    with (repo / "t.jsonl").open("a", encoding="utf-8") as handle:
        handle.writelines(json.dumps(row) + "\n" for row in rows)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, git_shard_rows: None) -> Path:
    """A repo whose window seat has a current note, a commit as old as the note and an empty transcript."""
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    _commit(root, EPOCH)
    _append(root)
    _write_note(root, NOTE)
    monkeypatch.setattr(guard, "find_session_instance", lambda _root, _sid: WINDOW_SEAT)
    return root


def _write_note(repo: Path, text: str) -> None:
    path = repo / ".claude" / "handover" / f"{WINDOW_SEAT}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    os.utime(path, (EPOCH, EPOCH))


def _payload(repo: Path, source: str = "compact") -> dict[str, Any]:
    return {"session_id": "s-1", "cwd": str(repo), "source": source, "transcript_path": str(repo / "t.jsonl")}


def _before(repo: Path) -> None:
    assert seat_notes.precompact_text({**_payload(repo), "trigger": "auto"}) is not None


def _after(repo: Path, source: str = "compact", seat: str = WINDOW_SEAT) -> str | None:
    return hook.compact_reconcile_line(_payload(repo, source), repo, {"SESSION_ROLE": seat})


def _rows(repo: Path) -> list[dict[str, Any]]:
    files = sorted((repo / AGENT_MONITORING / "data").glob("*/*.precompact.jsonl"))
    return [json.loads(line) for path in files for line in path.read_text(encoding="utf-8").splitlines()]


def _states(repo: Path) -> list[tuple[str, str]]:
    return [(row["check"], row["state"]) for row in _rows(repo)]


def test_the_seat_used_here_is_a_roster_seat() -> None:
    """A seat the roster does not know gets no check."""
    assert WINDOW_SEAT in {role.role for role in load_roster().roles}


@pytest.mark.parametrize(("minutes", "stale"), [(9, False), (11, True)])
@pytest.mark.parametrize("activity", ["commit", "dispatch"])
def test_activity_between_the_two_checks(repo: Path, activity: str, minutes: int, stale: bool) -> None:
    """The first check says current; the second sees the work done since, past the 10-minute tolerance."""
    _before(repo)
    when = EPOCH + minutes * 60
    if activity == "commit":
        _commit(repo, when)
    else:
        _append(repo, _dispatch(when))
    _append(repo, {"type": "system", "subtype": "compact_boundary"}, {"type": "user", "message": {"content": "summary"}})
    line = _after(repo)
    assert _states(repo) == [("before", "current"), ("after", "stale" if stale else "current")]
    if not stale:
        assert line is None
        return
    assert line is not None and "\n" not in line
    assert line.startswith("seat-notes: your note was stale at the compaction (") and OLDER in line
    assert line.endswith("update it before any other step.")


def test_an_idle_seat_gets_the_same_result_twice(repo: Path) -> None:
    """Two checks with nothing between them agree, for a current and for a stale note."""
    _before(repo)
    assert _after(repo) is None
    _append(repo, _dispatch(EPOCH + 3600))
    _before(repo)
    line = _after(repo)
    assert line is not None and OLDER in line
    assert _states(repo) == [("before", "current"), ("after", "current"), ("before", "stale"), ("after", "stale")]
    assert _rows(repo)[2]["reasons"] == _rows(repo)[3]["reasons"]


@pytest.mark.parametrize(("text", "state", "reason"), [
    (None, "missing", "no handover note"), ("no such line\n", "stale", "no `Reconciled against:` line"),
    (NOTE.replace("- item: next\n", ""), "stale", "no `## NOW` heading with an item")])
def test_the_full_check_runs_after_a_compaction(repo: Path, text: str | None, state: str, reason: str) -> None:
    """A missing note and each other reason of the full check are named."""
    if text is None:
        (repo / ".claude" / "handover" / f"{WINDOW_SEAT}.md").unlink()
    else:
        _write_note(repo, text)
    line = _after(repo)
    assert line is not None and f"was {state} at" in line and reason in line
    (row,) = _rows(repo)
    assert (row["session_id"], row["seat"], row["check"], row["state"]) == ("s-1", WINDOW_SEAT, "after", state)


@pytest.mark.parametrize("source", ["startup", "resume", "clear"])
def test_a_window_seat_is_checked_only_after_a_compaction(repo: Path, source: str) -> None:
    """Any other start prints and records nothing."""
    _write_note(repo, "no such line\n")
    assert _after(repo, source) is None and _rows(repo) == []


def test_a_session_without_a_known_seat_writes_no_row(repo: Path) -> None:
    """A name outside the roster has no record."""
    assert _after(repo, seat="no-such-seat") is None and _rows(repo) == []


def test_a_note_older_than_the_rules_page_is_named(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The rules changed after the date the note was reconciled against."""
    monkeypatch.setattr(seat_notes, "load_page", lambda _root, _pages=(): seat_notes.Page((), "a" * 40, "2026-12-10"))
    line = _after(repo)
    assert line is not None and "reconciled against rules_in_force 2026-01-01" in line and "/clear" not in line


def test_a_failed_check_is_recorded_and_silent(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An error gives an `unknown` row and no line."""
    monkeypatch.setattr(seat_notes, "precompact_state", lambda *_: 1 / 0)
    assert _after(repo) is None
    assert _states(repo) == [("after", "unknown")]


def test_a_failed_row_write_keeps_the_line(repo: Path) -> None:
    """The line does not depend on the record."""
    _write_note(repo, "no such line\n")
    (repo / "agent-working").write_text("a file where the directory would be", encoding="utf-8")
    assert _after(repo) is not None


@pytest.mark.parametrize("broken", ["precompact_state", "compacted_note_line"])
def test_an_error_never_costs_the_card(repo: Path, monkeypatch: pytest.MonkeyPatch, broken: str) -> None:
    """The whole SessionStart context still has the card and the note."""
    monkeypatch.setenv("SESSION_ROLE", WINDOW_SEAT)
    monkeypatch.setattr(seat_notes, broken, lambda *_: 1 / 0)
    # the manifest is the real one, the note and the git state are the repo's
    monkeypatch.setattr(hook, "handover_base", lambda _root: repo)
    monkeypatch.setattr(seat_notes, "handover_base", lambda _root: repo)
    context = hook.build_context(_payload(repo), {"SESSION_ROLE": WINDOW_SEAT}, _REPO_ROOT, st.state_root(repo), repo)
    assert f"You are `{WINDOW_SEAT}`" in context and "- item: next" in context
    assert "at the compaction" not in context


def test_a_dispatch_far_back_is_still_found(repo: Path) -> None:
    """A dispatch one stretch before the compaction does not drop out of the part read."""
    _append(repo, _dispatch(EPOCH + 3600), *({"type": "user", "pad": "x" * 1024 * 1024} for _ in range(3)))
    line = _after(repo)
    assert line is not None and OLDER in line

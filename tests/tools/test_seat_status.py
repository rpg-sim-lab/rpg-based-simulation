"""seat_status.py: three read-only views (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS, AC3)."""
from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import seat_status as ss  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions import status_lines as sl  # noqa: E402
from tools.sessions.host_queue import ledger  # noqa: E402

# Inspected (not produced by a run of the queue): the header of the live ledger on 2026-12-22.
HEADER = "#id\tseat\tkit\tkit_sha256\thead\tenv\tstatus\trc\tsummary\tlast\tasked\tapproved\tstarted\tended"
PLANNER = "agent-working-planner-u24"
LEAD = "lead-planner-u24"


def _row(job: str, status: str) -> str:
    return "\t".join([job, "seat", "/kit.sh", "sha", "head", "-", status, "-", "-", "-", "t", "-", "-", "-"])


def _queue(tmp_path: Path, *lines: str) -> Path:
    folder = tmp_path / "queue"
    folder.mkdir()
    (folder / "host_queue.tsv").write_text("".join(f"{line}\n" for line in lines))
    return folder


def _state(tmp_path: Path) -> Path:
    root = tmp_path / "state"
    st.record_start(root, st.Binding(session_id="s", role=PLANNER, source="startup", worktree="/w", branch="b",
                                     transcript_path="", process=None, manifest_digest="d", ts="2026-12-20T00:00:00Z"))
    st.record_start(root, st.Binding(session_id="l", role=LEAD, source="startup", worktree="/w", branch="b",
                                     transcript_path="", process=None, manifest_digest="d", ts="2026-12-20T00:00:00Z"))
    (root / "_runs").mkdir()
    (root / "_runs" / "r1.json").write_text(json.dumps({"seat": PLANNER, "ticket_id": "TCK-X"}))
    (root / "_runs" / "bad.json").write_text("{")
    (root / "context_over").mkdir()  # a marker folder of the state root, not a seat
    sl.post(PLANNER, LEAD, "status", "done", "plain", root=root)
    sl.post(PLANNER, LEAD, "owner_flag", "blocked", "flag", root=root)
    sl.post(LEAD, PLANNER, "status", "done", "other", root=root)
    return root


def test_fixture_header_is_the_queue_header() -> None:
    """Fixture header is the queue header."""
    assert HEADER == ledger.HEADER and ss.LEDGER_COLUMNS == ledger.COLUMNS


def test_three_views(tmp_path: Path) -> None:
    """Three views."""
    root = _state(tmp_path)
    queue = _queue(tmp_path, HEADER, _row("q1", "ended"), _row("q2", "running"), _row("q3", "approved"),
                   _row("q4", "asked"), _row("q5", "stopped"))
    before = sorted(p for p in root.rglob("*"))
    view = ss.build_view(root, queue)
    assert view["seats"] == [{"seat": PLANNER, "liveness": "orphaned", "tickets": ["TCK-X"]},
                             {"seat": LEAD, "liveness": "orphaned", "tickets": []}]
    assert view["queue"]["counts"] == {"asked": 1, "approved": 1, "running": 1, "ended": 1, "stopped": 1}
    assert view["queue"]["oldest_waiting"] == "q3"
    assert [row["seat"] for row in view["unread"]] == [LEAD, PLANNER]
    lead = view["unread"][0]
    assert (lead["unread"], lead["owner_flag"]) == (2, 1) and "owner_flag" in lead["lines"][0]
    assert sorted(p for p in root.rglob("*")) == before and sl.unread_count(LEAD, root=root) == 2


def test_torn_last_ledger_line_is_left_out_and_other_width_is_unrecognised(tmp_path: Path) -> None:
    """Torn last ledger line is left out and other width is unrecognised."""
    queue = _queue(tmp_path, HEADER, _row("q1", "asked"))
    path = queue / "host_queue.tsv"
    path.write_text(path.read_text() + "q2\tseat")
    assert ss.build_view(tmp_path, path)["queue"]["counts"]["asked"] == 1
    path.write_text(f"{HEADER}\nq1\tseat\tasked\n")
    queue_view = ss.build_view(tmp_path, path)["queue"]
    assert queue_view["note"] == ss.UNRECOGNISED and queue_view["counts"] is None


def test_missing_state_root_prints_an_empty_view_and_writes_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Missing state root prints an empty view and writes nothing."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path / "none")
    monkeypatch.delenv("HOST_QUEUE_ROOT", raising=False)
    assert ss.main([]) == 0
    assert "  none" in capsys.readouterr().out and not list(tmp_path.iterdir())


def _main_both_ways(args: list[str], capsys: pytest.CaptureFixture) -> tuple[str, dict]:
    assert ss.main(args) == 0
    line = next(x for x in capsys.readouterr().out.splitlines() if x.startswith("host queue:"))
    assert ss.main([*args, "--json"]) == 0
    return line, json.loads(capsys.readouterr().out)["queue"]


def test_no_queue_path_says_the_queue_was_not_read(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """No queue path says the queue was not read."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path / "none")
    monkeypatch.delenv("HOST_QUEUE_ROOT", raising=False)
    line, queue = _main_both_ways([], capsys)
    assert line == f"host queue: {ss.NO_QUEUE_PATH}" and "--queue" in line and "$HOST_QUEUE_ROOT" in line
    assert queue == {"counts": None, "oldest_waiting": None, "note": ss.NO_QUEUE_PATH}


@pytest.mark.parametrize("make", [lambda p: None, lambda p: p.mkdir(), lambda p: (p / "host_queue.tsv").mkdir(parents=True)],
                         ids=["absent", "folder without ledger", "ledger is a folder"])
def test_unreadable_queue_names_the_path(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture,
        make: Callable[[Path], None]) -> None:
    """Unreadable queue names the path."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path / "none")
    target = tmp_path / "queue"
    make(target)
    named = target / "host_queue.tsv" if target.is_dir() else target
    line, queue = _main_both_ways(["--queue", str(target)], capsys)
    assert line == f"host queue: {ss.UNREADABLE} {named}" and "=" not in line
    assert queue["counts"] is None and str(named) in queue["note"]


def test_header_only_ledger_prints_zero_counts_and_no_note(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Header only ledger prints zero counts and no note."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path / "none")
    line, queue = _main_both_ways(["--queue", str(_queue(tmp_path, HEADER))], capsys)
    assert line == "host queue: asked=0 approved=0 running=0 ended=0 oldest_waiting=-"
    assert queue["counts"] == dict.fromkeys(ss.QUEUE_STATES, 0) and queue["note"] is None


def test_json_shape(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Json shape."""
    root = _state(tmp_path)
    monkeypatch.setattr(st, "state_root", lambda cwd=".": root)
    monkeypatch.delenv("HOST_QUEUE_ROOT", raising=False)
    assert ss.main(["--json"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == {"seats", "queue", "unread"}

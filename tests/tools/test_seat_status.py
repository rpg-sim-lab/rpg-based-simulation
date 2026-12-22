"""seat_status.py: three read-only views (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS, AC3)."""
from __future__ import annotations

import json
import sys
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
    assert ss.build_view(tmp_path, path)["queue"]["note"] == ss.UNRECOGNISED


def test_missing_state_root_and_queue_print_an_empty_view(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Missing state root and queue print an empty view."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path / "none")
    assert ss.main(["--queue", str(tmp_path / "missing")]) == 0
    out = capsys.readouterr().out
    assert "  none" in out and "oldest_waiting=-" in out and not (tmp_path / "none").exists()


def test_json_shape(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Json shape."""
    root = _state(tmp_path)
    monkeypatch.setattr(st, "state_root", lambda cwd=".": root)
    monkeypatch.delenv("HOST_QUEUE_ROOT", raising=False)
    assert ss.main(["--json"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == {"seats", "queue", "unread"}

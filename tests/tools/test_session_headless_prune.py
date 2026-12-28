"""`headless_cli prune-logs` and `wait --through-quiet`, on temporary state roots only
(TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import headless_cli as hc  # noqa: E402
from tools.sessions import headless_prune as hp  # noqa: E402
from tools.sessions import headless_runs as hr  # noqa: E402

PLANNER = "agent-working-planner-u24"
ENV = {"SESSION_ROLE": PLANNER}


def _days_ago(days: float) -> str:
    return hr._stamp(datetime.now(timezone.utc) - timedelta(days=days))


def _run(root: Path, name: str, *, planner: str = PLANNER, ended: str | None = None, status: str = "ok",
         supervisor: dict | None = None) -> Path:
    record = hr.RunRecord(
        run_id=name, ticket_id=f"TCK-{name}", seat="seat-3", role="seat", phase="build", step="x", planner=planner,
        host_lead="lead", session_id="s", worktree=f"/wt/{name}", branch="b", base_sha="0" * 40,
        supervisor=supervisor, started_at=_days_ago(40), deadline_at=_days_ago(39), max_budget_usd=1.0,
        status=status, ended_at=_days_ago(30) if ended is None else (ended or None),
    )
    hr._write(root, record)
    folder = hr.run_dir(root, record.ticket_id, name)
    (folder / "report.json").write_text("{}", encoding="utf-8")
    (folder / "stream.jsonl").write_text("x" * 100, encoding="utf-8")
    (folder / "pack").mkdir()
    (folder / "pack" / "pack.md").write_text("y" * 50, encoding="utf-8")
    return folder


def _names(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir())


FULL = ["pack", "report.json", "run.json", "stream.jsonl"]
KEPT = ["report.json", "run.json"]


def test_without_apply_it_lists_and_removes_nothing(tmp_path):
    folder = _run(tmp_path, "r1")
    done = hp.prune(tmp_path, ENV)
    assert [(r.run_id, r.bytes) for r in done.runs] == [("r1", 150)] and _names(folder) == FULL
    assert not (hr.runs_dir(tmp_path) / hp.PRUNE_LOG).exists()


def test_apply_keeps_the_record_and_the_report_and_logs_once(tmp_path):
    folder = _run(tmp_path, "r1")
    record = (folder / "run.json").read_bytes()
    hp.prune(tmp_path, ENV, apply=True)
    assert _names(folder) == KEPT and (folder / "run.json").read_bytes() == record
    assert hp.prune(tmp_path, ENV, apply=True).runs == ()
    (line,) = (hr.runs_dir(tmp_path) / hp.PRUNE_LOG).read_text(encoding="utf-8").splitlines()
    row = json.loads(line)
    assert (row["run_id"], row["ticket_id"], row["bytes"], row["seat"]) == ("r1", "TCK-r1", 150, PLANNER)
    assert [r.run_id for r in hr.all_runs(tmp_path)] == ["r1"]


def test_the_workers_tmp_tree_is_removed(tmp_path):
    folder = _run(tmp_path, "r1")
    (folder / "tmp" / "pytest-0" / "deep").mkdir(parents=True)
    (folder / "tmp" / "pytest-0" / "deep" / "f").write_text("z" * 7, encoding="utf-8")
    done = hp.prune(tmp_path, ENV, apply=True)
    assert [r.bytes for r in done.runs] == [157] and _names(folder) == KEPT


@pytest.mark.parametrize("kw", [
    {"ended": ""},  # open
    {"ended": "", "status": "stalled"},
    {"ended": "", "supervisor": {"pid": 2 ** 22, "start": "1", "cmdline": "gone"}},  # orphaned
    {"status": "stalled"},
    {"ended": _days_ago(13)},  # too young
    {"ended": "not a time"},
])
def test_an_open_stalled_orphaned_young_or_undated_run_is_left_alone(tmp_path, kw):
    folder = _run(tmp_path, "r1", **kw)
    assert hp.prune(tmp_path, ENV, apply=True).runs == () and _names(folder) == FULL


def test_a_run_record_that_cannot_be_read_is_left_alone(tmp_path):
    folder = _run(tmp_path, "r1")
    (folder / "run.json").write_text("{cut", encoding="utf-8")
    assert hp.prune(tmp_path, ENV, apply=True).runs == () and _names(folder) == FULL


def test_a_run_with_a_live_process_is_left_alone(tmp_path):
    name = f"live-{uuid.uuid4().hex[:8]}"
    folder = _run(tmp_path, name)
    proc = subprocess.Popen(["sleep", "30"], env={**os.environ, hr.MARKER: name}, start_new_session=True)
    try:
        deadline = time.monotonic() + 5
        while not hr.marked_processes(name) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert hp.prune(tmp_path, ENV, apply=True).runs == () and _names(folder) == FULL
    finally:
        proc.kill()
        proc.wait()


def test_the_age_can_be_set(tmp_path):
    folder = _run(tmp_path, "r1", ended=_days_ago(3))
    hp.prune(tmp_path, ENV, older_than_days=2, apply=True)
    assert _names(folder) == KEPT
    with pytest.raises(hr.RunRefused, match="0 or more"):
        hp.prune(tmp_path, ENV, older_than_days=-1)


def test_another_planners_run_is_skipped_and_counted(tmp_path):
    folder = _run(tmp_path, "r1", planner="rpg-planner")
    done = hp.prune(tmp_path, ENV, apply=True)
    assert (done.runs, done.other_planner) == ((), 1) and _names(folder) == FULL


@pytest.mark.parametrize("environ,why", [({**ENV, hr.MARKER: "r9"}, "worker may not"), ({}, "SESSION_ROLE")])
def test_a_worker_and_a_session_without_a_seat_are_refused(tmp_path, environ, why):
    folder = _run(tmp_path, "r1")
    with pytest.raises(hr.RunRefused, match=why):
        hp.prune(tmp_path, environ, apply=True)
    assert _names(folder) == FULL


def test_a_symlink_is_unlinked_and_never_followed(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("z" * 1000, encoding="utf-8")
    folder = _run(tmp_path, "r1")
    (folder / "dir-link").symlink_to(outside)
    (folder / "file-link").symlink_to(outside / "keep.txt")
    (folder / "pack" / "inner-link").symlink_to(outside)
    done = hp.prune(tmp_path, ENV, apply=True)
    assert _names(folder) == KEPT and (outside / "keep.txt").read_text(encoding="utf-8") == "z" * 1000
    assert done.runs[0].bytes < 1000


def test_a_symlinked_run_folder_is_not_entered(tmp_path):
    real = _run(tmp_path / "elsewhere", "r1")
    ticket = hr.runs_dir(tmp_path) / "TCK-r1"
    ticket.mkdir(parents=True)
    (ticket / "r1").symlink_to(real)
    assert hp.prune(tmp_path, ENV, apply=True).runs == () and _names(real) == FULL


def test_the_command_lists_then_removes(tmp_path, monkeypatch, capsys):
    folder = _run(tmp_path, "r1")
    monkeypatch.setattr(hc.st, "state_root", lambda *_: tmp_path)
    monkeypatch.setenv("SESSION_ROLE", PLANNER)
    monkeypatch.delenv(hr.MARKER, raising=False)
    assert hc.main(["prune-logs"]) == 0 and "would remove 150 bytes in 1 runs" in capsys.readouterr().out
    assert _names(folder) == FULL
    assert hc.main(["prune-logs", "--apply"]) == 0 and "removed 150 bytes in 1 runs" in capsys.readouterr().out
    assert _names(folder) == KEPT


# ---- wait --through-quiet -------------------------------------------------------------------------

def test_wait_through_quiet_passes_a_stalled_run_and_returns_when_it_ends(tmp_path, monkeypatch):
    folder = _run(tmp_path, "r1", ended="", status="stalled")
    monkeypatch.setattr(hc.st, "state_root", lambda *_: tmp_path)
    monkeypatch.setattr(hr, "reconcile", lambda *_: None)
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) == 3:
            hr.update(tmp_path, "r1", ended_at=_days_ago(0), status="ok")

    monkeypatch.setattr(hc.time, "sleep", sleep)
    assert hc.main(["wait", "r1", "--through-quiet"]) == 0 and len(polls) == 3 and folder.is_dir()


def test_wait_without_the_flag_returns_three_for_a_stalled_run(tmp_path, monkeypatch):
    _run(tmp_path, "r1", ended="", status="stalled")
    monkeypatch.setattr(hc.st, "state_root", lambda *_: tmp_path)
    monkeypatch.setattr(hr, "reconcile", lambda *_: None)
    assert hc.main(["wait", "r1"]) == 3
    assert hc.main(["wait", "none", "--through-quiet"]) == 2

"""The run record of one disposable headless worker: store, claim, reconcile and close.

One record per run at `<git-common-dir>/session-roles/_runs/<ticket>/<run_id>/run.json`, next to the worker's
stream, report and pack. A run is **open while `ended_at` is null**; only open runs count for claims and are
reconciled. One lock (`_runs/.claim.lock`) covers every claim and every write; only outer functions take it.
A worker's processes are those whose environment carries `HEADLESS_RUN_ID=<run_id>`
(TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, plan sections 2 and 9).
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, fields, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from tools.delivery.host_test_caps import host_tag
from tools.sessions import headless_stream as hs
from tools.sessions import state as st
from tools.sessions import status_lines as sl
from tools.sessions.resolve import instance_ids

RUNS_DIR = "_runs"
MARKER = "HEADLESS_RUN_ID"
DEADLINE = "HEADLESS_DEADLINE"  # epoch seconds at which the worker is ended; `host_wait.sh` reads it
RECORD_VERSION = 1
QUIET_AFTER_S = 20 * 60
KILL_GRACE_S = 10
CLAUDE_COPY = "claude.json"  # the worker's private copy of ~/.claude.json, gone when the run closes
_TS = "%Y-%m-%dT%H:%M:%SZ"
_REPO_ROOT = Path(__file__).resolve().parents[2]


class RunRefused(ValueError):
    """A claim or a command that must not happen; the message says why."""


@dataclass(frozen=True)
class RunRequest:
    """What the planner asked for."""

    run_id: str
    ticket_id: str
    role: str  # the base role id; the claim picks the slot
    phase: str
    step: str
    planner: str
    session_id: str
    worktree: str
    branch: str
    base_sha: str
    timeout_s: int
    max_budget_usd: float


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    ticket_id: str
    seat: str
    role: str
    phase: str
    step: str
    planner: str
    host_lead: str
    session_id: str
    worktree: str
    branch: str
    base_sha: str
    supervisor: dict | None
    started_at: str
    deadline_at: str
    max_budget_usd: float
    v: int = RECORD_VERSION
    child: dict | None = None
    stop_requested: bool = False
    status: str = "running"
    ended_at: str | None = None
    rc: int | None = None
    timed_out: bool = False
    denials: list = field(default_factory=list)  # {tool, command, reason, ours, owner_sentence}
    bad_tools: list = field(default_factory=list)
    start_error: str | None = None  # why the worker could never have done its step
    peak_context_tokens: int = 0
    cost_usd: float | None = None
    reported_status: str | None = None
    head_sha: str | None = None
    changed_files: list = field(default_factory=list)
    commands: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    question: str | None = None
    question_for: str | None = None
    open_questions: list = field(default_factory=list)
    next_step_safe: str | None = None
    waiting_job: str | None = None
    planner_notified_at: str | None = None
    notified_at: str | None = None


def _stamp(moment: datetime) -> str:
    return moment.strftime(_TS)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---- store ---------------------------------------------------------------------------------------

def runs_dir(root: Path) -> Path:
    return root / RUNS_DIR


def run_dir(root: Path, ticket_id: str, run_id: str) -> Path:
    for part in (ticket_id, run_id):
        if not part or "/" in part or part.startswith("."):
            raise RunRefused(f"unusable id {part!r}")
    return runs_dir(root) / ticket_id / run_id


def lock(root: Path):
    return st._locked(runs_dir(root) / ".claim.lock")


def _write(root: Path, record: RunRecord) -> None:
    st._atomic_write(run_dir(root, record.ticket_id, record.run_id) / "run.json", asdict(record))


def _load_file(path: Path) -> RunRecord | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return RunRecord(**{f.name: raw[f.name] for f in fields(RunRecord) if f.name in raw})
    except (OSError, ValueError, TypeError):
        return None


def all_runs(root: Path) -> list[RunRecord]:
    """Every readable record, oldest first."""
    found = (_load_file(p) for p in runs_dir(root).glob("*/*/run.json"))
    return sorted((r for r in found if r), key=lambda r: (r.started_at, r.run_id))


def find_run(root: Path, run_id: str) -> RunRecord | None:
    return next((r for r in all_runs(root) if r.run_id == run_id), None)


def _update(root: Path, run_id: str, **changes: Any) -> RunRecord:
    """Re-read under the caller's lock and change only the named fields."""
    record = find_run(root, run_id)
    if record is None:
        raise RunRefused(f"no run {run_id}")
    record = replace(record, **changes)
    _write(root, record)
    return record


def update(root: Path, run_id: str, **changes: Any) -> RunRecord:
    with lock(root):
        return _update(root, run_id, **changes)


# ---- processes -----------------------------------------------------------------------------------

def _has_marker(pid: int, needle: bytes, proc_root: Path) -> bool:
    try:
        return needle in (proc_root / str(pid) / "environ").read_bytes().split(b"\0")
    except OSError:  # gone, or another user's process
        return False


def marked_processes(run_id: str, proc_root: Path = Path("/proc")) -> list[int]:
    """Every live process of this worker, whatever process group or session it is in."""
    needle = f"{MARKER}={run_id}".encode()
    try:
        names = os.listdir(proc_root)
    except OSError:
        return []
    return [int(n) for n in names if n.isdigit() and int(n) != os.getpid() and _has_marker(int(n), needle, proc_root)]


def signal_marked(run_id: str, signum: int, proc_root: Path = Path("/proc")) -> None:
    needle = f"{MARKER}={run_id}".encode()
    for pid in marked_processes(run_id, proc_root):
        if _has_marker(pid, needle, proc_root):  # re-checked just before the signal: pids are reused
            try:
                os.kill(pid, signum)
            except ProcessLookupError:
                pass


def end_processes(run_id: str, grace_s: float | None = None) -> None:
    """TERM the worker's processes, then KILL what is left after the grace."""
    signal_marked(run_id, signal.SIGTERM)
    deadline = time.monotonic() + (KILL_GRACE_S if grace_s is None else grace_s)
    while marked_processes(run_id) and time.monotonic() < deadline:
        time.sleep(0.2)
    signal_marked(run_id, signal.SIGKILL)


# ---- claim ---------------------------------------------------------------------------------------

def host_lead_for(tag: str) -> str:
    """The lead of the host the worker runs on: role names do not carry it."""
    return "lead-planner-u24" if tag == "u24desktop" else "lead-planner"


def _free_slot(root: Path, role: str, max_sessions: int, open_runs: list[RunRecord]) -> str:
    busy = {r.seat for r in open_runs}
    for slot in reversed(instance_ids(role, max_sessions)[1:]):  # never slot 1: it is the long-lived seat
        instance = st.read_instance(root, slot)
        if slot not in busy and (instance is None or st.liveness(instance) != st.LIVE):
            return slot
    raise RunRefused(f"no free slot of {role}")


def claim(root: Path, request: RunRequest, supervisor: st.ProcessId, max_sessions: int,
          max_open: int, max_per_planner: int) -> RunRecord:
    """Reconcile, check ticket, worktree, planner, host cap, slot and lease, and write the record: all in one lock."""
    with lock(root):
        _reconcile_unlocked(root)
        open_runs = [r for r in all_runs(root) if r.ended_at is None]
        for other in open_runs:
            if other.ticket_id == request.ticket_id:
                raise RunRefused(f"ticket {request.ticket_id} already has the open run {other.run_id}")
            if other.worktree == request.worktree:
                raise RunRefused(f"worktree {request.worktree} is used by the open run {other.run_id}")
        mine = [r.run_id for r in open_runs if r.planner == request.planner]
        if len(mine) >= max_per_planner:
            raise RunRefused(f"{request.planner} already has the open run {', '.join(mine)} "
                             f"(the limit is {max_per_planner} per planner)")
        if len(open_runs) >= max_open:
            raise RunRefused(f"{len(open_runs)} headless runs are open on this host (the limit is {max_open})")
        seat = _free_slot(root, request.role, max_sessions, open_runs)
        lease = st.read_lease(root, request.worktree)
        if lease is not None and lease.role != seat:
            raise RunRefused(f"the writer lease of {request.worktree} is held by {lease.role}")
        started = _now()
        record = RunRecord(
            run_id=request.run_id, ticket_id=request.ticket_id, seat=seat, role=request.role, phase=request.phase,
            step=request.step, planner=request.planner, host_lead=host_lead_for(host_tag(_REPO_ROOT)),
            session_id=request.session_id, worktree=request.worktree, branch=request.branch,
            base_sha=request.base_sha, supervisor=asdict(supervisor), started_at=_stamp(started),
            deadline_at=_stamp(started + timedelta(seconds=request.timeout_s)),
            max_budget_usd=request.max_budget_usd,
        )
        _write(root, record)
    return record


def spawn_unless_stopped(root: Path, run_id: str,
                         spawn: Callable[[], subprocess.Popen]) -> subprocess.Popen | None:
    """Look for a stop and start the worker under one hold of the lock, so no stop falls between the two."""
    with lock(root):
        record = find_run(root, run_id)
        if record is None or record.ended_at or record.stop_requested:
            return None
        child = spawn()
        identity = st.process_identity(child.pid)
        _update(root, run_id, child=asdict(identity) if identity else None)
    return child


def close_unstarted(root: Path, run_id: str) -> None:
    """End, as failed, a claimed run whose preparation broke before a worker was started."""
    with lock(root):
        record = _update(root, run_id, status="failed", ended_at=_stamp(_now()))
        _drop_claude_copy(run_dir(root, record.ticket_id, run_id))


# ---- close and reconcile -------------------------------------------------------------------------

def _git_lines(worktree: str, *args: str) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", worktree, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return out.stdout.splitlines() if out.returncode == 0 else []


def _observed_work(record: RunRecord) -> tuple[str | None, list[str]]:
    """(head sha, files changed since the start, committed or not), read from the worktree."""
    head = _git_lines(record.worktree, "rev-parse", "HEAD")
    changed = set(_git_lines(record.worktree, "diff", "--name-only", record.base_sha, "HEAD"))
    changed.update(line[3:] for line in _git_lines(record.worktree, "status", "--porcelain"))
    return (head[0] if head else None), sorted(changed)


def read_json_object(path: Path) -> dict:
    """A run folder's JSON file (`report.json`, the settings copies); empty when missing or unreadable."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _read_rules(folder: Path) -> tuple[list[str], list[str]]:
    """(deny rules of the worker's settings file, ask rules of the project), as copied into the run folder."""
    deny = read_json_object(folder / "settings.json").get("permissions", {}).get("deny", [])
    ask = read_json_object(folder / "project_settings.json").get("permissions", {}).get("ask", [])
    return list(deny), list(ask)


def _denial_row(denial: hs.Denial, ticket_id: str, deny: list[str], ask: list[str]) -> dict:
    ours = hs.is_own_limit(denial, deny, ask)
    command = " ".join(denial.command.split())
    return {"tool": denial.tool, "command": command, "reason": denial.reason, "ours": ours,
            "owner_sentence": None if ours else f"I approve {command or denial.tool} for {ticket_id}"}


def _drop_claude_copy(folder: Path) -> None:
    (folder / CLAUDE_COPY).unlink(missing_ok=True)


def _close_unlocked(root: Path, record: RunRecord, rc: int | None) -> RunRecord:
    folder = run_dir(root, record.ticket_id, record.run_id)
    _drop_claude_copy(folder)
    stream = hs.parse_stream(folder / "stream.jsonl")
    report = read_json_object(folder / "report.json")
    deny, ask = _read_rules(folder)
    denials = [_denial_row(d, record.ticket_id, deny, ask) for d in stream.denials]
    bad = record.bad_tools or hs.extra_tools(stream.tools)
    start_error = hs.untrusted_workspace(folder / "worker.err")
    past = _now() >= datetime.strptime(record.deadline_at, _TS).replace(tzinfo=timezone.utc)
    status, timed_out = hs.final_status(hs.Outcome(
        bool(bad or start_error), record.stop_requested, any(not d["ours"] for d in denials), rc, stream.has_result, past,
        stream.result_is_error, report.get("status")))
    head, changed = _observed_work(record)
    return _update(
        root, record.run_id, status=status, ended_at=_stamp(_now()), rc=rc, timed_out=timed_out, denials=denials,
        bad_tools=bad, start_error=start_error, peak_context_tokens=stream.peak_context_tokens, cost_usd=stream.cost_usd,
        reported_status=report.get("status"), head_sha=head, changed_files=changed,
        commands=report.get("commands", []), evidence=report.get("evidence", []), question=report.get("question"),
        question_for=report.get("question_for"), open_questions=report.get("open_questions", []),
        next_step_safe=report.get("next_step_safe"), waiting_job=report.get("waiting_job"),
    )


def close(root: Path, run_id: str, rc: int | None) -> RunRecord:
    """Finalise an open run; an already ended one is returned unchanged."""
    with lock(root):
        record = find_run(root, run_id)
        if record is None:
            raise RunRefused(f"no run {run_id}")
        return record if record.ended_at else _close_unlocked(root, record, rc)


def _quiet(root: Path, record: RunRecord) -> bool:
    try:
        stream = run_dir(root, record.ticket_id, record.run_id) / "stream.jsonl"
        return time.time() - stream.stat().st_mtime > QUIET_AFTER_S
    except OSError:
        return False


def _reconcile_unlocked(root: Path) -> None:
    """Close runs whose supervisor and processes are all gone; mark quiet live ones. Never kills."""
    for record in all_runs(root):
        if record.ended_at is not None:
            continue
        supervised = st.is_live(st.ProcessId(**record.supervisor) if record.supervisor else None)
        working = bool(marked_processes(record.run_id))
        if not supervised and not working:
            _close_unlocked(root, record, None)
            continue
        status = "stalled" if working and _quiet(root, record) else "running"
        if status != record.status:
            _update(root, record.run_id, status=status)


def is_orphaned(record: RunRecord) -> bool:
    """Open, its supervisor gone, its worker still running."""
    supervisor = st.ProcessId(**record.supervisor) if record.supervisor else None
    return record.ended_at is None and not st.is_live(supervisor) and bool(marked_processes(record.run_id))


def reconcile(root: Path) -> None:
    with lock(root):
        _reconcile_unlocked(root)
    notify_ended(root)


def request_stop(root: Path, run_id: str, grace_s: float | None = None) -> RunRecord:
    """Mark the run stopped, end its processes, and close it if nobody else will."""
    with lock(root):
        record = find_run(root, run_id)
        if record is None:
            raise RunRefused(f"no run {run_id}")
        if record.ended_at:
            return record
        _update(root, run_id, stop_requested=True)
    end_processes(run_id, grace_s)
    reconcile(root)
    return find_run(root, run_id) or record


def went_on_after_refusal(record: RunRecord) -> bool:
    """Ended with a refused call and a report other than `blocked` (counted for the try of #1093 8135267411)."""
    return bool(record.ended_at and record.denials) and record.reported_status not in (None, "blocked")


# ---- status lines ---------------------------------------------------------------------------------

def _one_line(text: str) -> str:
    return " ".join(text.split())[:sl.SUMMARY_MAX]


def _planner_summary(record: RunRecord) -> str:
    ours = sum(1 for d in record.denials if d["ours"])
    parts = [f"{record.ticket_id} {record.phase} run {record.run_id}: {record.status}"]
    if record.start_error:
        parts.append(record.start_error[:200])
    if ours:
        parts.append(f"{ours} calls refused by the worker's own limits")
    if record.question:
        parts.append(f"asks: {record.question}")
    if record.waiting_job:
        parts.append(f"waiting on job {record.waiting_job}")
    if record.next_step_safe:
        parts.append(f"next: {record.next_step_safe}")
    return _one_line("; ".join(parts))


def _post(root: Path, record: RunRecord, to: str, summary: str) -> bool:
    kind = "question" if record.status == "question" else "status"
    evidence = (str(run_dir(root, record.ticket_id, record.run_id) / "run.json"),)
    try:
        sl.post(record.seat, to, kind, record.status, summary, ticket_id=record.ticket_id, step=record.phase,
                requires_action=record.status in ("question", "blocked"), evidence=evidence, root=root)
    except (sl.StatusError, OSError) as exc:
        print(f"status line for run {record.run_id} to {to} not posted: {exc}")
        return False
    return True


def notify_ended(root: Path) -> None:
    """Post the lines every ended run still owes; `notified_at` is set only once all of them are written.

    At least once: a crash between a post and its mark repeats that line.
    """
    for record in all_runs(root):
        if record.ended_at is None or record.notified_at is not None:
            continue
        told = record.planner_notified_at is not None
        if not told and _post(root, record, record.planner, _planner_summary(record)):
            update(root, record.run_id, planner_notified_at=_stamp(_now()))
            told = True
        refused = next((d for d in record.denials if not d["ours"]), None)
        lead_told = refused is None or _post(root, record, record.host_lead, _one_line(
            f"{record.ticket_id}: a worker's call was refused. Owner types: {refused['owner_sentence']}"))
        if told and lead_told:
            update(root, record.run_id, notified_at=_stamp(_now()))

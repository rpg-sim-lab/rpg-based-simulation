"""The detached process that claims a run, starts its worker, watches it and closes the record.

Started by `headless_cli start` in its own session, so it outlives the planner's tool call and a /clear. It
writes one JSON line on stdout (claimed, or why not) and then logs to the run folder. Limits and refusals:
TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, plan sections 2, 6 and 9.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import headless_sandbox as sb  # noqa: E402
from tools.sessions import headless_stream as hs  # noqa: E402
from tools.sessions import headless_worker as hw  # noqa: E402
from tools.sessions import seat_board  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions.launch import Target, card_path, resolve_target  # noqa: E402
from tools.sessions.resolve import instance_ids  # noqa: E402
from tools.sessions.roster import load_roster  # noqa: E402

POLL_S = 1.0


def _card_root(target: Target, worktree: Path) -> Path:
    return worktree if card_path(target.role, worktree).is_file() else _REPO_ROOT


def claim_and_prepare(state_root: Path, request: hr.RunRequest, settings_ref: str,
                      rulings: Path | None) -> tuple[hr.RunRecord, Target]:
    """Everything that can refuse happens before the record is written; the files follow the claim."""
    limits = hw.load_limits(_REPO_ROOT, settings_ref)
    roster = load_roster(_REPO_ROOT)
    role = roster.role(request.role)
    if role is None:
        raise hr.RunRefused(f"unknown role {request.role!r}")
    seats = {i: r.role for r in roster.roles for i in instance_ids(r.role, r.max_sessions)}
    if request.planner not in seats:
        raise hr.RunRefused(f"unknown planner seat {request.planner!r}: the end of the run would reach nobody")
    if seats[request.planner] not in role.accepts_dispatch_from:
        raise hr.RunRefused(f"{request.role} does not accept dispatch from {request.planner}")
    files = hw.read_ref_files(_REPO_ROOT, settings_ref, request.role)
    pack = hw.build_pack(state_root, Path(request.worktree), request.ticket_id, request.phase, request.step,
                         cap_tokens=limits.pack_cap_tokens, rulings=rulings, check_rules=limits.check_rules)
    me = st.process_identity(os.getpid())
    if me is None:
        raise hr.RunRefused("the supervisor's own process identity is not readable from /proc")
    sb.check_sandbox()
    sb.require_host_paths(limits.sandbox, Path.home())
    record = hr.claim(state_root, request, me, role.max_sessions, limits.max_open_runs_per_host,
                      limits.open_runs_of(request.planner))
    try:
        hw.write_run_files(hr.run_dir(state_root, record.ticket_id, record.run_id), files, pack)
        target = resolve_target(record.seat, roster)
        if target is None:
            raise hr.RunRefused(f"the roster has no seat {record.seat!r}")
    except Exception:
        hr.close_unstarted(state_root, record.run_id)
        raise
    return record, target


def _watch(state_root: Path, record: hr.RunRecord, child: subprocess.Popen, folder: Path,
           timeout_s: int) -> int | None:
    """Wait for the worker and every process it started; end them at the deadline or on a wrong tool list."""
    deadline = time.monotonic() + timeout_s + hw.KILL_AFTER_S
    tools_checked = False
    while child.poll() is None or hr.marked_processes(record.run_id):
        current = hr.find_run(state_root, record.run_id)
        if current is not None and current.stop_requested:
            hr.end_processes(record.run_id)
        if hs.untrusted_workspace(folder / "worker.err"):
            hr.end_processes(record.run_id)  # without the project's allow rules the worker can do nothing
        if not tools_checked:
            tools = hs.parse_stream(folder / "stream.jsonl").tools
            if tools is not None:
                tools_checked = True
                extra = hs.extra_tools(tools)
                if extra:
                    hr.update(state_root, record.run_id, bad_tools=extra)
                    hr.end_processes(record.run_id)
        if time.monotonic() > deadline:
            hr.end_processes(record.run_id)
            deadline = time.monotonic() + timeout_s
        time.sleep(POLL_S)
    return child.wait()


def supervise(state_root: Path, record: hr.RunRecord, target: Target, timeout_s: int,
              limits_ref: str | None = None) -> None:
    """Start the worker unless the run was stopped meanwhile, watch it, close the record."""
    folder = hr.run_dir(state_root, record.ticket_id, record.run_id)
    worktree = Path(record.worktree)
    limits = hw.load_limits(_REPO_ROOT, limits_ref)
    env = hw.worker_env(os.environ, record.seat, record.run_id, folder, limits.worker_env)
    env[hr.DEADLINE] = str(int(time.time()) + timeout_s)
    confine = sb.sandbox_argv(worktree, folder, st.state_root(worktree).parent, limits.sandbox, Path.home())
    argv = confine + hw.worker_argv(target, record, folder, _card_root(target, worktree), timeout_s)

    def spawn() -> subprocess.Popen:
        with (folder / "stream.jsonl").open("wb") as out, (folder / "worker.err").open("wb") as err:
            # argv comes from the role registry, the run record and fixed flags; no shell.
            return subprocess.Popen(argv, cwd=record.worktree, env=env, stdin=subprocess.DEVNULL,  # nosemgrep
                                    stdout=out, stderr=err, start_new_session=True)

    child = hr.spawn_unless_stopped(state_root, record.run_id, spawn)
    if child is None:
        hr.close(state_root, record.run_id, None)
        return
    rc = _watch(state_root, record, child, folder, timeout_s)
    hr.close(state_root, record.run_id, rc)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Supervise one headless worker (started by headless_cli).")
    ap.add_argument("--request", required=True, help="the run request as JSON")
    ap.add_argument("--state-root", required=True)
    ap.add_argument("--settings-ref", required=True)
    ap.add_argument("--rulings")
    a = ap.parse_args(argv)
    state_root = Path(a.state_root)
    request = hr.RunRequest(**json.loads(a.request))
    try:
        record, target = claim_and_prepare(state_root, request, a.settings_ref,
                                           Path(a.rulings) if a.rulings else None)
    except (hr.RunRefused, st.StateError, OSError, ValueError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), flush=True)
        return 2
    print(json.dumps({"ok": True, "run_id": record.run_id, "seat": record.seat}), flush=True)
    log = os.open(hr.run_dir(state_root, record.ticket_id, record.run_id) / "supervisor.log",
                  os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    os.dup2(log, sys.stdout.fileno())
    os.dup2(log, sys.stderr.fileno())
    try:
        supervise(state_root, record, target, request.timeout_s, a.settings_ref)
    finally:
        hr.notify_ended(state_root)
        seat_board.start_writer(state_root)  # the status page shows how the run ended
    return 0


if __name__ == "__main__":
    sys.exit(main())

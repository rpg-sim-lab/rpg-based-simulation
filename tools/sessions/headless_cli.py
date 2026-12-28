#!/usr/bin/env python3
"""Planner commands for disposable headless implementer workers: start, wait, runs, stop, end, prune-logs; `report`
is the worker's.

    python3 -m tools.sessions.headless_cli start --ticket TCK-... --role <role> --phase build --step "..." \\
        --planner <seat> --worktree <path> [--branch <topic>]
    python3 -m tools.sessions.headless_cli wait <run_id> [--through-quiet]  # 0 ok, 1 ended otherwise, 2 no run, 3 quiet
    python3 -m tools.sessions.headless_cli runs [--all]
    python3 -m tools.sessions.headless_cli stop <run_id>
    python3 -m tools.sessions.headless_cli end <ticket>     # removes the finished worker's worktree, after checks
    python3 -m tools.sessions.headless_cli prune-logs [--older-than-days N] [--apply]  # lists without --apply

TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from dataclasses import asdict
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import headless_end as he  # noqa: E402
from tools.sessions import headless_prune as hp  # noqa: E402
from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import headless_stream as hs  # noqa: E402
from tools.sessions import headless_worker as hw  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions.launch import ensure_worktree, preflight  # noqa: E402
from tools.sessions.roster import load_roster  # noqa: E402

SUPERVISOR = Path(__file__).resolve().parent / "headless_supervisor.py"
EXIT_OK, EXIT_ENDED_OTHERWISE, EXIT_NO_RUN, EXIT_QUIET = 0, 1, 2, 3
STEP_CONTEXT_TOKENS = 200_000  # a run that peaks here or above was given too big a step
REFUSED_SHOWN = 300  # characters of a refused command that `wait` prints


def _git(worktree: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(worktree), *args], capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise hr.RunRefused(f"git {args[0]} failed in {worktree}: {out.stderr.strip()}")
    return out.stdout.strip()


def _ready_worktree(a: argparse.Namespace) -> Path:
    """The per-ticket worktree, created from origin/main only when `--branch` asks for it; never a stale one."""
    wt = Path(a.worktree).resolve()
    role = load_roster(_REPO_ROOT).role(a.role)
    if role is None:
        raise hr.RunRefused(f"unknown role {a.role!r}")
    if not wt.is_dir():
        for line in ensure_worktree(wt, None, _REPO_ROOT, apply=True, role=role, topic=a.branch):
            print(line)
        if not wt.is_dir():
            raise hr.RunRefused(f"no worktree at {wt}")
    go, notes = preflight(wt, allow_stale=False)
    if not go:
        raise hr.RunRefused(f"{wt} is not current: merge origin/main in that worktree first. " + " ".join(notes[:-1]))
    return wt


def _granted_limits(a: argparse.Namespace) -> tuple[int, float]:
    """(timeout seconds, budget) of a start the caller may make: origin/main's grant and limits, never raised."""
    seat = he.check_authority(_REPO_ROOT, he.START_ACTION, os.environ)
    if a.planner != seat:
        raise hr.RunRefused(f"--planner {a.planner} is not you ({seat})")
    if a.settings_ref != hw.LIMITS_REF:
        raise hr.RunRefused(f"--settings-ref must be {hw.LIMITS_REF}")
    limits = hw.load_limits(_REPO_ROOT)
    if a.phase not in limits.phases:
        raise hr.RunRefused(f"unknown phase {a.phase!r}; one of {', '.join(limits.phases)}")
    timeout_s, budget = limits.phases[a.phase]
    if a.timeout is not None and not 0 < a.timeout * 60 <= timeout_s:
        raise hr.RunRefused(f"--timeout must be 1 to {timeout_s // 60} minutes for {a.phase}: it is never raised")
    if a.budget is not None and not 0 < a.budget <= budget:
        raise hr.RunRefused(f"--budget must be above 0 and at most {budget} USD for {a.phase}: it is never raised")
    return (a.timeout * 60 if a.timeout else timeout_s), a.budget or budget


def _require_open_pr(wt: Path) -> None:
    """A fix run on a closed ticket is for an open PR of the worktree's branch; anything else is refused."""
    branch = _git(wt, "rev-parse", "--abbrev-ref", "HEAD")
    argv = ["gh", "pr", "list", "--head", branch, "--state", "open", "--json", "number"]
    try:
        out = subprocess.run(argv, cwd=wt, capture_output=True, text=True, timeout=60)
        if out.returncode != 0:
            raise hr.RunRefused(f"the ticket is closed and gh cannot list the PR of {branch}: {out.stderr.strip()}")
        found = json.loads(out.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        raise hr.RunRefused(f"the ticket is closed and gh cannot list the PR of {branch}: {exc}") from exc
    if not found:
        raise hr.RunRefused(f"the ticket is closed and {branch} has no open PR")


def start(a: argparse.Namespace) -> int:
    rulings = Path(a.rulings).resolve() if a.rulings is not None else None
    if rulings is not None:
        hw.readable_rulings(rulings)
    timeout_s, budget = _granted_limits(a)
    wt = _ready_worktree(a)
    if a.phase == "fix" and hw.closed_ticket(wt, a.ticket) is not None:
        _require_open_pr(wt)
    request = hr.RunRequest(
        run_id=f"r{time.strftime('%Y%m%d%H%M%S', time.gmtime())}-{uuid.uuid4().hex[:6]}", ticket_id=a.ticket,
        role=a.role, phase=a.phase, step=a.step, planner=a.planner, session_id=str(uuid.uuid4()), worktree=str(wt),
        branch=_git(wt, "rev-parse", "--abbrev-ref", "HEAD"), base_sha=_git(wt, "rev-parse", "HEAD"),
        timeout_s=timeout_s, max_budget_usd=budget,
    )
    argv = [sys.executable, str(SUPERVISOR), "--request", json.dumps(asdict(request)),
            "--state-root", str(st.state_root(_REPO_ROOT)), "--settings-ref", a.settings_ref]
    if rulings is not None:
        argv += ["--rulings", str(rulings)]
    # our own supervisor with our own argv; no shell. A new session, so the caller's end does not reach it.
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,  # nosemgrep
                            text=True, start_new_session=True)
    assert proc.stdout is not None and proc.stderr is not None  # both are PIPE above
    line = proc.stdout.readline()
    if not line:
        print(f"the supervisor ended without answering: {proc.stderr.read().strip()}", file=sys.stderr)
        return EXIT_ENDED_OTHERWISE
    answer = json.loads(line)
    if not answer["ok"]:
        print(f"refused: {answer['error']}", file=sys.stderr)
        return EXIT_ENDED_OTHERWISE
    print(f"started {answer['run_id']} on {answer['seat']}; wait: python3 -m tools.sessions.headless_cli wait "
          f"{answer['run_id']}")
    return EXIT_OK


def report(a: argparse.Namespace) -> int:
    run_id = os.environ.get(hr.MARKER, "")
    root = st.state_root()
    record = hr.find_run(root, run_id) if run_id else None
    if record is None:
        raise hr.RunRefused(f"report is for a headless worker: ${hr.MARKER} names no run")
    payload = {
        "status": a.status, "commands": a.command, "evidence": a.evidence, "question": a.question,
        "question_for": a.question_for, "open_questions": a.open_question, "next_step_safe": a.next_step_safe,
        "waiting_job": a.waiting_job, "decided": a.decided, "tried": a.tried, "left": a.left,
    }
    st._atomic_write(hr.run_dir(root, record.ticket_id, run_id) / "report.json", payload)
    print(f"reported {a.status} for {run_id}")
    return EXIT_OK


def _describe(record: hr.RunRecord) -> str:
    state = "orphaned, " if hr.is_orphaned(record) else ""
    end = record.ended_at or "open"
    line = f"{record.run_id}  {record.ticket_id}  {record.seat}  {record.phase}  {state}{record.status}  {end}"
    if record.ended_at and record.peak_context_tokens > 0:
        cost = "" if record.cost_usd is None else f", {record.cost_usd:.2f} USD"
        line += f"  peak {record.peak_context_tokens // 1000}k context{cost}"
        if record.peak_context_tokens >= STEP_CONTEXT_TOKENS:
            line += "  step too big for one run: cut the next one smaller"
    if record.denials:
        line += f"  {len(record.denials)} refused" + (", went on" if hr.went_on_after_refusal(record) else "")
    return line


def wait(a: argparse.Namespace) -> int:
    root = st.state_root(_REPO_ROOT)
    while True:
        hr.reconcile(root)
        record = hr.find_run(root, a.run_id)
        if record is None:
            print(f"no run {a.run_id}", file=sys.stderr)
            return EXIT_NO_RUN
        if record.ended_at or (record.status == "stalled" and not a.through_quiet):
            print(_describe(record))
            for denial in record.denials:
                print(f"  refused {denial['tool']}: {denial['command'][:REFUSED_SHOWN]}")
            if not record.ended_at:
                return EXIT_QUIET
            return EXIT_OK if record.status == "ok" else EXIT_ENDED_OTHERWISE
        time.sleep(a.poll)


def runs(a: argparse.Namespace) -> int:
    root = st.state_root(_REPO_ROOT)
    hr.reconcile(root)
    shown = [r for r in hr.all_runs(root) if a.all or r.ended_at is None]
    for record in shown:
        print(_describe(record))
    if not shown:
        print("no runs" if a.all else "no open runs")
    return EXIT_OK


def stop(a: argparse.Namespace) -> int:
    print(_describe(hr.request_stop(st.state_root(_REPO_ROOT), a.run_id)))
    return EXIT_OK


def end(a: argparse.Namespace) -> int:
    done = he.end(_REPO_ROOT, st.state_root(_REPO_ROOT), a.ticket, Path.cwd())
    print(f"removed {done.worktree} (PR #{done.pr}); branch {done.branch} is kept")
    if done.output.files:
        print(f"test output removed with it: {done.output.files} files, {done.output.size / 1e6:.1f} MB; "
              f"runs: {', '.join(done.output.runs) or 'none'}")
    if done.saved_rows:
        print(f"saved {done.saved_rows} monitoring rows; commit: {' '.join(done.saved_to)}")
    return EXIT_OK


def prune_logs(a: argparse.Namespace) -> int:
    done = hp.prune(st.state_root(_REPO_ROOT), older_than_days=a.older_than_days, apply=a.apply)
    verb = "removed" if a.apply else "would remove"
    for row in done.runs:
        print(f"{verb} {row.bytes} bytes of {row.run_id}  {row.ticket_id}")
    print(f"{verb} {sum(r.bytes for r in done.runs)} bytes in {len(done.runs)} runs; "
          f"{done.other_planner} runs of another planner skipped")
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Disposable headless implementer workers.")
    sub = ap.add_subparsers(dest="verb", required=True)
    s = sub.add_parser("start")
    for flag in ("--ticket", "--role", "--phase", "--step", "--planner", "--worktree"):
        s.add_argument(flag, required=True)
    s.add_argument("--branch", help="topic for a new worktree branch when --worktree does not exist")
    s.add_argument("--rulings", help="a file of rulings to put in the start pack")
    s.add_argument("--timeout", type=int, help="minutes, at most the phase's (default)")
    s.add_argument("--budget", type=float, help="USD cap, at most the phase's (default)")
    s.add_argument("--settings-ref", default=hw.LIMITS_REF, help="only origin/main: where the limits are read")
    r = sub.add_parser("report")
    r.add_argument("--status", choices=hs.REPORT_STATUSES, required=True)
    for flag in ("--command", "--evidence", "--open-question", "--decided", "--tried", "--left"):
        r.add_argument(flag, action="append", default=[])
    for flag in ("--question", "--question-for", "--next-step-safe", "--waiting-job"):
        r.add_argument(flag)
    w = sub.add_parser("wait")
    w.add_argument("run_id")
    w.add_argument("--poll", type=float, default=5.0)
    w.add_argument("--through-quiet", action="store_true", help="keep waiting on a quiet run until it ends")
    p = sub.add_parser("prune-logs")
    p.add_argument("--older-than-days", type=int, default=hp.DEFAULT_AGE_DAYS)
    p.add_argument("--apply", action="store_true", help="remove; without it, only list")
    sub.add_parser("runs").add_argument("--all", action="store_true")
    sub.add_parser("stop").add_argument("run_id")
    sub.add_parser("end").add_argument("ticket")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = _parser().parse_args(argv)
    handler = {"start": start, "report": report, "wait": wait, "runs": runs, "stop": stop, "end": end,
               "prune-logs": prune_logs}[a.verb]
    try:
        return handler(a)
    except (hr.RunRefused, st.StateError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return EXIT_ENDED_OTHERWISE


if __name__ == "__main__":
    sys.exit(main())

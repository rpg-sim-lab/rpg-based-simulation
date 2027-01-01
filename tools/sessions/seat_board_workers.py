"""The worker rows of the status page, read from the run records (TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS).

A worker writes nothing itself. Listed are the open runs, and for one day the newest run of a ticket that ended without
finishing it, so that a ticket that waits for a test or an answer stays visible.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
from collections.abc import Callable
from pathlib import Path

from tools.agent_working_paths import TICKETS
from tools.sessions import seat_board as sb

KEPT_FOR = dt.timedelta(hours=24)
# A run's end state -> the state on the page. `ok` finished its step and `stopped` was ended on purpose: not listed.
UNFINISHED = {"waiting_host": "waiting_host", "question": "question", "blocked": "blocked", "stalled": "stalled",
              "failed": "failed", "died": "failed"}
GIT_TIMEOUT_S = 10


def title(worktree: str, ticket: str) -> str:
    """The line under `## Title` of the run's ticket; "" when there is none."""
    try:
        path = Path(worktree) / TICKETS / "inprogress" / f"{ticket}.md"
        rows = path.read_text(encoding="utf-8").split("\n## Title\n", 1)[1].strip().splitlines()
        return sb.safe_text(rows[0])
    except (OSError, IndexError, ValueError):
        return ""


def _items(value: object) -> list[str]:
    found = value if isinstance(value, list) else [value]
    return [str(v).strip() for v in found if v and str(v).strip()]


def report_text(record: dict, report: dict) -> str:
    """What the run said at its end: its question, what it did, what it waits for and what is left."""
    parts = _items(record.get("question")) + _items(record.get("start_error")) + _items(report.get("evidence"))
    for name, key in (("Waits for job", "waiting_job"), ("Open question", "open_questions"), ("Left", "left"),
                      ("Decided", "decided"), ("Tried", "tried")):
        parts += [f"{name}: {item}" for item in _items(report.get(key))]
    return "\n".join(parts)


def _ticket_done(worktree: str, ticket: str) -> bool:
    """The ticket is closed in the run's own tree or on main: its work may go out under another branch's PR."""
    name = f"{TICKETS.as_posix()}/done/{ticket}.md"
    if (Path(worktree) / name).is_file():
        return True
    try:
        asked = subprocess.run(["git", "cat-file", "-e", f"origin/main:{name}"], cwd=Path(__file__).parent,
                               capture_output=True, timeout=GIT_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return asked.returncode == 0


def _still_unfinished(record: dict, now: dt.datetime, branch_has_pr: Callable[[str], bool]) -> bool:
    ended = sb.parse_time(record["ended_at"])
    return (record.get("status") in UNFINISHED and ended is not None and now - ended <= KEPT_FOR
            and not _ticket_done(record.get("worktree", ""), record["ticket_id"])
            and not branch_has_pr(record.get("branch", "")))


def _read(path: Path) -> dict:
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def _row(record: dict, folder: Path, domain: str, host: str) -> dict:
    open_run = not record["ended_at"]
    said = "" if open_run else report_text(record, _read(folder / "report.json"))
    status = record.get("status", "running")
    return {"domain": domain, "ticket": record["ticket_id"],
            "title": title(record.get("worktree", ""), record["ticket_id"]),
            "start": sb._local(record["started_at"]), "host": host,
            "state": status if open_run else UNFINISHED[status],
            "last": sb.first_sentence(said), "text": sb.message_text(said)}


def rows(root: Path, domain_of: Callable[[str], str], host: str, now: dt.datetime,
         branch_has_pr: Callable[[str], bool]) -> tuple[list[dict], int]:
    """(the worker rows, how many run records could not be read)."""
    found, unread, newest = [], 0, {}
    runs = []
    for path in (root / "_runs").glob("*/*/run.json"):
        record = _read(path)
        if not all(isinstance(record.get(k), str) for k in ("ticket_id", "role", "started_at")) or "ended_at" not in record:
            unread += 1
            continue
        runs.append((record["started_at"], path.parent.name, path.parent, record))
    runs.sort(key=lambda run: run[:2])
    for _, run_id, _, record in runs:
        newest[record["ticket_id"]] = run_id
    for _, run_id, folder, record in runs:
        listed = not record["ended_at"] or (
            newest[record["ticket_id"]] == run_id and _still_unfinished(record, now, branch_has_pr))
        if listed:
            found.append(_row(record, folder, domain_of(record["role"]), host))
    return found, unread

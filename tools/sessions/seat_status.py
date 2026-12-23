#!/usr/bin/env python3
"""One read-only view for the lead: seats and tickets, the host queue, unread status lines
(TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS).

    python3 tools/sessions/seat_status.py [--queue PATH] [--json]

`PATH` is the host queue directory or its `host_queue.tsv`, given by `--queue` or `$HOST_QUEUE_ROOT`; there is no
built-in path. No lock is taken, no cursor moves and nothing is written; exit 0. A queue that was not read (no path, or
an unreadable or unrecognised ledger) prints a note and no counts.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import state as st  # noqa: E402
from tools.sessions import status_lines as sl  # noqa: E402

LEDGER_NAME = "host_queue.tsv"
LEDGER_COLUMNS = 14  # the v5/v6 line; any other width is not guessed at
QUEUE_STATES = ("asked", "approved", "running", "ended")
WAITING = ("asked", "approved")
RUNS_DIR = "_runs"
UNRECOGNISED = "ledger format unrecognised"
NO_QUEUE_PATH = "queue not read: pass --queue or set $HOST_QUEUE_ROOT"
UNREADABLE = "queue not read: cannot read"


def _run_tickets(root: Path) -> dict[str, list[str]]:
    """seat -> ticket ids of open runs, when `_runs/` exists. An unreadable record is skipped."""
    found: dict[str, list[str]] = {}
    base = root / RUNS_DIR
    for path in sorted(base.rglob("*.json")) if base.is_dir() else ():
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            seat, ticket = record.get("seat") or record.get("role"), record["ticket_id"]
        except (OSError, ValueError, KeyError, AttributeError):
            continue
        if record.get("ended_at"):  # only open runs hold a seat
            continue
        if seat and ticket not in found.setdefault(str(seat), []):
            found[str(seat)].append(str(ticket))
    return found


def _seats(root: Path) -> list[dict]:
    tickets = _run_tickets(root)
    seats: dict[str, str] = {}
    for entry in sorted(root.iterdir()) if root.is_dir() else ():
        if not (entry / st.INSTANCE).is_file():  # `context_over` and the `_` folders are not seats
            continue
        try:
            instance = st.read_instance(root, entry.name)
            if instance is not None:
                seats[entry.name] = st.liveness(instance)
        except (st.StateError, OSError):
            seats[entry.name] = "unreadable"
    return [{"seat": seat, "liveness": seats.get(seat, "no instance"), "tickets": tickets.get(seat, [])}
            for seat in sorted(seats.keys() | tickets.keys())]


def _queue(queue_path: Path | None) -> dict:
    view: dict = {"counts": None, "oldest_waiting": None, "note": None}
    if queue_path is None:
        view["note"] = NO_QUEUE_PATH
        return view
    path = queue_path / LEDGER_NAME if queue_path.is_dir() else queue_path
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        view["note"] = f"{UNREADABLE} {path}"
        return view
    complete = text[: text.rfind("\n") + 1]  # a torn last line is left out
    rows = [line.split("\t") for line in complete.split("\n") if line and not line.startswith("#")]
    if any(len(row) != LEDGER_COLUMNS for row in rows):
        view["note"] = UNRECOGNISED
        return view
    view["counts"] = dict.fromkeys(QUEUE_STATES, 0)
    for row in rows:
        status = row[6]
        view["counts"][status] = view["counts"].get(status, 0) + 1
        if status in WAITING and view["oldest_waiting"] is None:
            view["oldest_waiting"] = row[0]
    return view


def _unread(root: Path) -> list[dict]:
    found = []
    for seat in sl.recipients(root):
        result = sl.read(seat, peek=True, root=root)
        if not result.lines:
            continue
        found.append({"seat": seat, "unread": sl.unread_count(seat, root=root),
                      "urgent": sum(line.urgent for line in result.lines),
                      "owner_flag": sum(line.kind == "owner_flag" for line in result.lines),
                      "over_cap": result.carried_unread > sl.CARRY_CAP,
                      "lines": [sl.format_line(line) for line in
                                sorted(result.lines, key=lambda x: (x.kind != "owner_flag", not x.urgent, x.seq))]})
    return sorted(found, key=lambda row: (not row["owner_flag"], not row["urgent"], row["seat"]))


def build_view(root: Path, queue_path: Path | None = None) -> dict:
    """The three views over the state root `root`."""
    root = Path(root)
    return {"seats": _seats(root), "queue": _queue(queue_path), "unread": _unread(root)}


def _print(view: dict) -> None:
    print("seats:")
    for row in view["seats"]:
        print(f"  {row['seat']:<40} {row['liveness']:<12} {' '.join(row['tickets'])}".rstrip())
    if not view["seats"]:
        print("  none")
    queue = view["queue"]
    if queue["counts"] is None:
        print(f"host queue: {queue['note']}")
    else:
        counts = " ".join(f"{name}={number}" for name, number in queue["counts"].items())
        print(f"host queue: {counts} oldest_waiting={queue['oldest_waiting'] or '-'}")
    print("unread status lines:")
    for row in view["unread"]:
        cap = f", over the carry cap of {sl.CARRY_CAP}" if row["over_cap"] else ""
        print(f"  {row['seat']}: {row['unread']} unread, {row['urgent']} urgent, {row['owner_flag']} owner_flag{cap}")
        for line in row["lines"]:
            print(f"    {line}")
    if not view["unread"]:
        print("  none")


def main(argv: list[str] | None = None) -> int:
    """Print the view; 0 unless this is not a git repository."""
    ap = argparse.ArgumentParser(description="Read-only view of seats, host queue and unread status lines.")
    ap.add_argument("--queue", help="host queue directory or ledger file (default: $HOST_QUEUE_ROOT)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    queue = a.queue or os.environ.get("HOST_QUEUE_ROOT")
    try:
        root = st.state_root()
    except st.StateError as exc:
        print(f"seat_status: {exc}", file=sys.stderr)
        return 2
    view = build_view(root, Path(queue) if queue else None)
    if a.json:
        print(json.dumps(view, indent=2))
    else:
        _print(view)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""`headless_cli prune-logs`: remove the logs of old closed runs; `run.json` and `report.json` stay.

A run folder is pruned only when its record is readable, closed longer ago than the age, not `stalled`, has no live
process, and the caller is its planner. Symlinks are unlinked, never followed. Each pruned run adds one line to
`<runs root>/pruned.jsonl`
(TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS).
"""
from __future__ import annotations

import json
import os
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools.sessions import headless_runs as hr

DEFAULT_AGE_DAYS = 14
KEEP = ("run.json", "report.json")
PRUNE_LOG = "pruned.jsonl"


@dataclass(frozen=True)
class Pruned:
    run_id: str
    ticket_id: str
    bytes: int


@dataclass(frozen=True)
class PruneResult:
    runs: tuple[Pruned, ...]  # removed, or what `--apply` would remove
    other_planner: int  # old enough, but another planner's


def _size(path: Path) -> int:
    """Bytes of the files and symlinks at `path`; a symlink counts as itself."""
    if path.is_symlink() or not path.is_dir():
        return path.lstat().st_size
    return sum(_size(child) for child in path.iterdir())


def _logs(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.name not in KEEP)


def _remove(path: Path) -> None:
    if path.is_symlink() or not path.is_dir():
        path.unlink()
    else:
        shutil.rmtree(path)  # unlinks the symlinks inside, never follows them


def _old_enough(record: hr.RunRecord, cutoff: datetime) -> bool:
    """Closed before `cutoff`; an open run, a `stalled` one and an unreadable end time never are."""
    if record.status == "stalled":
        return False
    try:
        ended = datetime.strptime(record.ended_at or "", hr._TS).replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return False
    return ended < cutoff


def _candidates(root: Path, cutoff: datetime) -> list[tuple[Path, hr.RunRecord]]:
    """(run folder, record) of every run whose logs may go. The folder is where the record was found."""
    found = []
    for path in sorted(hr.runs_dir(root).glob("*/*/run.json")):
        folder = path.parent
        if folder.is_symlink() or folder.parent.is_symlink() or path.is_symlink():
            continue
        record = hr._load_file(path)
        if record is None or (record.ticket_id, record.run_id) != (folder.parent.name, folder.name):
            continue
        if _old_enough(record, cutoff) and not hr.marked_processes(record.run_id):
            found.append((folder, record))
    return found


def _log(root: Path, row: Pruned, seat: str, now: datetime) -> None:
    line = {"time": hr._stamp(now), "run_id": row.run_id, "ticket_id": row.ticket_id, "bytes": row.bytes, "seat": seat}
    with (hr.runs_dir(root) / PRUNE_LOG).open("a", encoding="utf-8") as out:
        out.write(json.dumps(line) + "\n")


def prune(root: Path, environ: Mapping[str, str] = os.environ, *, older_than_days: int = DEFAULT_AGE_DAYS,
          apply: bool = False, now: datetime | None = None) -> PruneResult:
    """List, or with `apply` remove, the logs of the caller's old closed runs."""
    if environ.get(hr.MARKER):
        raise hr.RunRefused("a headless worker may not prune run logs")
    seat = environ.get("SESSION_ROLE", "")
    if not seat:
        raise hr.RunRefused("prune-logs needs SESSION_ROLE: only a run's planner may prune it")
    if older_than_days < 0:
        raise hr.RunRefused("--older-than-days must be 0 or more")
    now = now or datetime.now(timezone.utc)
    rows: list[Pruned] = []
    others = 0
    with hr.lock(root):
        for folder, record in _candidates(root, now - timedelta(days=older_than_days)):
            logs = _logs(folder)
            if not logs:
                continue
            if record.planner != seat:
                others += 1
                continue
            size = sum(_size(p) for p in logs)
            if apply:
                try:
                    for path in logs:
                        _remove(path)
                finally:  # a removal that broke half way is logged with what did go
                    size -= sum(_size(p) for p in _logs(folder))
                    _log(root, Pruned(record.run_id, record.ticket_id, size), seat, now)
            rows.append(Pruned(record.run_id, record.ticket_id, size))
    return PruneResult(tuple(rows), others)

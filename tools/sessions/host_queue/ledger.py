"""Python side of the v5 host-queue ledger: the same lock, the same line format, only columns 7 and 12.

v5 (vendored under v5/, never edited) writes `host_queue.tsv` through `hq_locked` (flock on `host_queue.lock`,
`host_queue_common.sh:27-33`) and `hq_set_unlocked` (an awk rewrite of the matched row, temp file + mv). This module is a
second writer that behaves the same way: it takes that flock, copies every unmatched line unchanged, rewrites only the
matched row, writes a temp file in the same directory and `os.replace`s it. It never creates a row (only host_ask.sh does).
"""

from __future__ import annotations

import fcntl
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

LEDGER = "host_queue.tsv"
LOCK = "host_queue.lock"
COLUMNS = 14
HEADER = "#id\tseat\tkit\tkit_sha256\thead\tenv\tstatus\trc\tsummary\tlast\tasked\tapproved\tstarted\tended"
STATUS_COL = 7
LAST_COL = 10
APPROVED_COL = 12
V6_STATUSES = ("cancelled", "timed_out", "oom_killed", "expired")  # written by v6; a v5 reader treats none of them as terminal
CLOSED_STATUSES = frozenset({"ended", "stopped", *V6_STATUSES})
LOCK_WAIT_SECONDS = 60.0  # hq_locked: flock -w 60


class LedgerError(RuntimeError):
    """LedgerError."""
    pass


class LockTimeout(LedgerError):  # noqa: N818 - named for the rc 75 lock-timeout state of the v5 shell tools
    """The queue lock was not obtained in time; nothing was written (v5 returns 75)."""


@contextmanager
def locked(root: Path, wait: float = LOCK_WAIT_SECONDS) -> Iterator[None]:
    """Locked."""
    fd = os.open(root / LOCK, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o664)  # bash opens it with >>
    try:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise LockTimeout(f"queue lock not obtained in {wait:g} s") from None
                time.sleep(0.05)
        yield
    finally:
        os.close(fd)  # closing releases the flock


def _clean(value: str) -> str:
    value = value.replace("\t", " ").replace("\n", " ")
    return value or "-"


def read_bytes(root: Path) -> bytes:
    """Read bytes."""
    try:
        return (root / LEDGER).read_bytes()
    except FileNotFoundError:
        return b""


def rows(root: Path) -> list[list[str]]:
    """Every non-comment row as its fields (readers take no lock, as in v5: the rewrite is atomic)."""
    out = []
    for line in read_bytes(root).decode("utf-8", "replace").split("\n"):
        if line and not line.startswith("#"):
            out.append(line.split("\t"))
    return out


def get(root: Path, job_id: str) -> list[str] | None:
    """Get."""
    return next((r for r in rows(root) if r[0] == job_id), None)


def atomic_write(path: Path, data: bytes) -> None:
    """Atomic write."""
    tmp = path.with_name(f"{path.name}.pytmp.{os.getpid()}")  # not the bash name, so a stale bash tmp never collides
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def set_columns_unlocked(root: Path, job_id: str, updates: dict[int, str]) -> bool:
    """Rewrite the rows whose first field is `job_id` (awk `$1 == id`), like hq_set_unlocked. Caller holds the lock."""
    if not set(updates) <= {STATUS_COL, LAST_COL, APPROVED_COL}:
        raise LedgerError(f"only columns {STATUS_COL}, {LAST_COL} and {APPROVED_COL} may be written, got {sorted(updates)}")
    lines = read_bytes(root).decode("utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    hit = False
    for i, line in enumerate(lines):
        fields = line.split("\t")
        if fields[0] != job_id:
            continue
        hit = True
        for col, value in updates.items():
            while len(fields) < col:
                fields.append("")
            fields[col - 1] = _clean(value)
        lines[i] = "\t".join(fields)
    if hit:
        atomic_write(root / LEDGER, ("\n".join(lines) + "\n").encode("utf-8"))
    return hit


def set_columns(root: Path, job_id: str, updates: dict[int, str], wait: float = LOCK_WAIT_SECONDS) -> bool:
    """Set columns."""
    with locked(root, wait):
        return set_columns_unlocked(root, job_id, updates)


def move_before_unlocked(root: Path, job_id: str, before_id: str) -> bool:
    """Move the line of `job_id` to just above the line of `before_id`; every other line keeps its bytes. Caller holds the lock.

    The runner takes the first "approved" line in file order, so this is how a logged priority exception changes the order.
    """
    lines = read_bytes(root).decode("utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    ids = [line.split("\t")[0] for line in lines]
    if job_id not in ids or before_id not in ids or job_id == before_id:
        return False
    moved = lines.pop(ids.index(job_id))
    ids = [line.split("\t")[0] for line in lines]
    lines.insert(ids.index(before_id), moved)
    atomic_write(root / LEDGER, ("\n".join(lines) + "\n").encode("utf-8"))
    return True

"""Reads a run's review record from a byte offset while the recorder may still be writing it (TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN).

Read only: it opens the file the recorder writes (``docs/observability/review_record.md``) and returns that file's own bytes, whole lines only. It never talks
to the recorder, the engine or the kernel. The size is taken once per read and everything, the closed state included, is read inside it.
"""
from __future__ import annotations

import errno
import json
import os
import stat
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator, Optional, Tuple

from src.observability.reporting.history_query import sanitize_id

DEFAULT_CHUNK_BYTES = 262_144
MAX_CHUNK_BYTES = 1_048_576
MAX_LINE_BYTES = 16 * 1_048_576  # a header or key row longer than the chunk asked for is sent alone, up to this

FIRST_FILE = "review_record.jsonl"
SECOND_FILE = "review_record_2.jsonl"  # the recorder's next free name (row_file.open_next_free)

_LINE_BLOCK_BYTES = 65_536
_FOOTER_TAIL_BYTES = 4096  # a footer is a few hundred bytes; a longer last line is not one
_CLOSE_REASONS = ("shutdown", "size_cap")


class UnknownRunError(Exception):
    """No folder of that name in the runs folder."""


class NoRecordError(Exception):
    """The run has no review record."""


class NotAPlainFileError(Exception):
    """The run folder or the record is a link, or not a regular file."""


class OffsetPastEndError(Exception):
    """The offset is beyond the file's size."""


class OffsetInsideLineError(Exception):
    """The offset is not the start of a line."""


class LineTooLongError(Exception):
    """One line is longer than ``MAX_LINE_BYTES``."""


@dataclass(frozen=True)
class RecordChunk:
    """One answer: whole lines from the offset asked for, and the file's state at the size they were read in."""

    data: bytes  # whole lines, possibly none
    next_offset: int
    file_size: int
    closed: bool  # the footer lies inside file_size
    close_reason: Optional[str]
    idle_seconds: float  # since the file last changed, by the host's clock
    later_files: bool


@contextmanager
def _record_fd(base_dir: str, run_id: str) -> Iterator[Tuple[int, int]]:
    """``(run folder fd, record fd)``, each opened from its parent's fd without following a link, so what is read is what was checked."""
    try:
        base_fd = os.open(os.path.realpath(base_dir), os.O_RDONLY | os.O_DIRECTORY)
    except FileNotFoundError:
        raise UnknownRunError(run_id) from None
    try:
        run_fd = _open_in(base_fd, run_id, os.O_RDONLY | os.O_DIRECTORY, UnknownRunError)
        try:
            file_fd = _open_in(run_fd, FIRST_FILE, os.O_RDONLY | os.O_NONBLOCK, NoRecordError)  # O_NONBLOCK: a pipe must not hold the request
            try:
                if not stat.S_ISREG(os.fstat(file_fd).st_mode):
                    raise NotAPlainFileError(run_id)
                yield run_fd, file_fd
            finally:
                os.close(file_fd)
        finally:
            os.close(run_fd)
    finally:
        os.close(base_fd)


# Only these say "it is not there". Any other failure (no descriptors left, a disk error) is raised as it is, so a follower is not told the run is gone.
_ABSENT_ERRNOS = (errno.ENOENT, errno.ENOTDIR, errno.ENAMETOOLONG)


def _open_in(dir_fd: int, name: str, flags: int, missing: type) -> int:
    try:
        return os.open(name, flags | os.O_NOFOLLOW, dir_fd=dir_fd)
    except OSError as error:
        if _is_link(dir_fd, name) or error.errno == errno.ENXIO:  # ENXIO: a socket
            raise NotAPlainFileError(name) from error
        if error.errno not in _ABSENT_ERRNOS:
            raise
        raise missing(name) from error


def _is_link(dir_fd: int, name: str) -> bool:
    try:
        return stat.S_ISLNK(os.stat(name, dir_fd=dir_fd, follow_symlinks=False).st_mode)
    except OSError:
        return False


def _read_exactly(fd: int, offset: int, length: int) -> bytes:
    parts = []
    while length > 0:
        part = os.pread(fd, length, offset)
        if not part:
            break  # the file is shorter than its size was; what is there is what there is
        parts.append(part)
        offset += len(part)
        length -= len(part)
    return b"".join(parts)


def _whole_lines(fd: int, offset: int, size: int, max_bytes: int) -> bytes:
    """The whole lines from ``offset`` that fit in ``max_bytes``; the first line alone when it does not fit; nothing while it is half written."""
    data = _read_exactly(fd, offset, min(max_bytes, size - offset))
    end = data.rfind(b"\n")
    if end >= 0:
        return data[:end + 1]
    parts, length = [data], len(data)
    while offset + length < size:
        block = _read_exactly(fd, offset + length, min(_LINE_BLOCK_BYTES, size - offset - length))
        if not block:
            break
        newline = block.find(b"\n")
        length += len(block) if newline < 0 else newline + 1
        if length > MAX_LINE_BYTES:
            raise LineTooLongError(offset)
        parts.append(block if newline < 0 else block[:newline + 1])
        if newline >= 0:
            return b"".join(parts)
    return b""


def _close_reason(fd: int, size: int) -> Optional[str]:
    """The footer's reason when the last line inside ``size`` is a whole footer row, else None."""
    start = max(0, size - _FOOTER_TAIL_BYTES)
    tail = _read_exactly(fd, start, size - start)
    if not tail.endswith(b"\n"):
        return None
    newline = tail.rfind(b"\n", 0, len(tail) - 1)
    if newline < 0 and start > 0:
        return None
    try:
        row = json.loads(tail[newline + 1:])
    except ValueError:
        return None
    if not isinstance(row, dict) or row.get("type") != "footer":
        return None
    reason = row.get("reason")
    return reason if reason in _CLOSE_REASONS else "unknown"  # it goes into a response header: only known words


def read_chunk(base_dir: str, run_id: str, offset: int, max_bytes: int, now: float) -> RecordChunk:
    """One chunk of the run's record from ``offset``. Raises ``ValueError`` for a bad run id and one of this module's errors for the rest."""
    with _record_fd(base_dir, sanitize_id(run_id)) as (run_fd, file_fd):
        info = os.fstat(file_fd)
        size = info.st_size
        if offset > size:
            raise OffsetPastEndError(offset)
        if offset and _read_exactly(file_fd, offset - 1, 1) != b"\n":
            raise OffsetInsideLineError(offset)
        data = _whole_lines(file_fd, offset, size, max_bytes) if offset < size else b""
        reason = _close_reason(file_fd, size)
        try:
            os.stat(SECOND_FILE, dir_fd=run_fd, follow_symlinks=False)
            later = True
        except FileNotFoundError:
            later = False
        return RecordChunk(data=data, next_offset=offset + len(data), file_size=size, closed=reason is not None, close_reason=reason,
                           idle_seconds=max(0.0, now - info.st_mtime), later_files=later)

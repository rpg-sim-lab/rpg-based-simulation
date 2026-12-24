"""
src/observability/row_file.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

The off-tick JSON-lines writer the run records share (moved out of the cause record): a bounded queue, its drain worker, and a footer written
directly at close. Rows are serialised with sorted keys on the drain worker's thread, never on the tick.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from dataclasses import dataclass, field
from typing import IO, Any, Callable, Dict, Optional, Tuple, cast

from src.observability.queue import (
    BoundedObservabilityQueue,
    PushStatus,
    QueueDrainWorker,
)

logger = logging.getLogger(__name__)


def open_next_free(directory: str, stem: str) -> Tuple[IO[str], str]:
    """A new ``{stem}.jsonl`` in ``directory``; a taken name gets the next suffix, so nothing is overwritten."""
    os.makedirs(directory, exist_ok=True)
    suffix = 1
    while True:
        tail = "" if suffix == 1 else f"_{suffix}"
        path = os.path.join(directory, f"{stem}{tail}.jsonl")
        try:
            return open(path, "x", encoding="utf-8"), path
        except FileExistsError:
            suffix += 1


@dataclass
class _Row:
    data: Dict[str, Any] = field(default_factory=dict)
    severity: str = "INFO"  # only to satisfy BoundedObservabilityQueue's shared interface


class RowFile:
    """One record's file. ``push`` from the tick, ``close`` once with the footer.

    ``bytes_written`` counts the bytes of every row line written. When it passes ``byte_cap`` the writer thread sets ``stopped``; the tick only reads it.
    ``written`` counts rows handed to the file. With ``flush_each_drain`` a failed flush (a full disk usually fails there, not in the write) is
    counted in ``flush_failures``: rows counted as written may then be missing, and the footer carries the count.
    """

    def __init__(self, path_factory: Callable[[], Tuple[IO[str], str]], queue_size: int, log_label: str, flush_each_drain: bool = False,
                 byte_cap: Optional[int] = None) -> None:
        self._file, self.path = path_factory()
        self._log_label = log_label
        self._byte_cap = byte_cap
        self._flush_each_drain = flush_each_drain
        self._lock = threading.Lock()
        self._closed = False
        self._stopped = False
        self.enqueued = 0
        self.written = 0
        self.write_failures = 0
        self.bytes_written = 0
        self.flush_failures = 0
        self.queue = BoundedObservabilityQueue(max_size=queue_size)
        self._worker = QueueDrainWorker(queue=self.queue, file_write_fn=self._write, flush_fn=self._flush if flush_each_drain else None)
        self._worker.start()

    @property
    def stopped(self) -> bool:
        """True once the written bytes passed the cap; never set without one."""
        return self._stopped

    def push(self, data: Dict[str, Any]) -> bool:
        """Queue one row; False when the queue is full and the row is dropped (the footer counts it)."""
        if self.queue.try_push(cast(Any, _Row(data=data))) is not PushStatus.SUCCESS:
            return False
        self.enqueued += 1
        return True

    def _write(self, row: Any) -> None:  # a _Row; Any because the shared drain worker is typed for event envelopes
        with self._lock:
            if self._closed:
                return  # counted by the footer: enqueued and written differ
            try:
                line = json.dumps(row.data, sort_keys=True) + "\n"
                self._file.write(line)
                self.written += 1
                self.bytes_written += len(line)  # json.dumps escapes non-ASCII, so characters are bytes
                if self._byte_cap is not None and self.bytes_written > self._byte_cap:
                    self._stopped = True
            except Exception:
                if not self.write_failures:
                    logger.exception("%s: a row could not be written", self._log_label)
                self.write_failures += 1

    def lost_rows_possible(self) -> int:
        """Failed writes plus failed flushes: when it grows, rows already counted may be missing from the file."""
        return self.write_failures + self.flush_failures

    def _flush(self) -> None:
        with self._lock:
            if self._closed:
                return
            try:
                self._file.flush()
            except Exception:
                if not self.flush_failures:
                    logger.exception("%s: a flush failed; rows counted as written may be missing", self._log_label)
                self.flush_failures += 1

    def close(self, footer: Dict[str, Any], discard_queued: bool = False) -> None:
        """Stop the worker, write what is still queued (or, with ``discard_queued``, count it as dropped), then the footer with the writer's counts as
        the last line, and close the file."""
        self._worker.stop()
        discarded = 0
        for row in self.queue.drain():
            if discard_queued:
                discarded += 1
            else:
                self._write(row)
        with self._lock:
            self._closed = True
            footer.update(rows_enqueued=self.enqueued, rows_written=self.written, write_failures=self.write_failures,
                          dropped=self.queue.dropped_count + discarded)
            if self._flush_each_drain:
                footer["flush_failures"] = self.flush_failures
            try:
                self._file.write(json.dumps(footer, sort_keys=True) + "\n")
            finally:
                self._file.close()

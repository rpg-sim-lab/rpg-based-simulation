"""
src/observability/cognition/goal_choice_trace_writer.py
───────────────────────────────────────────────────────────────────────────────
Goal-choice trace writer (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP).

Writes ``goal_choice_trace.jsonl`` (one JSON object per goal competition, sorted keys, evaluation order) and, at close,
``goal_choice_trace_summary.json`` (written / dropped counts) so a reader can tell a complete trace from one that lost entries
under queue pressure. Same hot-path contract as ``DecisionTraceWriter`` (docs/architecture/observability_hot_path_safety_contract.md
section 3): ``write_competition`` only builds the record and enqueues it on a bounded in-memory queue; a private drain worker does
the file I/O. Created by the Kernel only when the mode is not OFF and the ``OBS_GOAL_CHOICE_TRACE`` flag is on (off in every mode by default).
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Sequence, Tuple, cast

from src.observability.cognition.goal_choice_trace import SCHEMA_VERSION, build_record
from src.observability.config import ObservabilityConfig
from src.observability.queue import BoundedObservabilityQueue, QueueDrainWorker

logger = logging.getLogger(__name__)

TRACE_FILE_NAME = "goal_choice_trace.jsonl"
SUMMARY_FILE_NAME = "goal_choice_trace_summary.json"
# Per entity per tick, far more entries than the adventure trace: a larger floor for the bounded queue so a gate-world run does not
# overflow; the summary file still reports any drop.
MIN_QUEUE_SIZE = 100_000


@dataclass
class _GoalChoiceQueueItem:
    # Only to satisfy BoundedObservabilityQueue's shared severity interface (same convention as the decision trace writer).
    severity: str = "INFO"
    line: str = ""
    kinds: tuple[str, ...] = field(default_factory=tuple)


class GoalChoiceTraceWriter:
    """One instance per run. The file is opened lazily on the first write (append mode)."""

    def __init__(self, run_dir: str, max_queue_size: Optional[int] = None) -> None:
        self._path = os.path.join(run_dir, TRACE_FILE_NAME)
        self._summary_path = os.path.join(run_dir, SUMMARY_FILE_NAME)
        self._file: Optional[Any] = None
        self._closed = False
        self._records_written = 0
        self._kinds_seen: set[str] = set()
        size = max_queue_size if max_queue_size is not None else max(ObservabilityConfig.get_max_queue_size(), MIN_QUEUE_SIZE)
        self._queue = BoundedObservabilityQueue(max_size=size)
        self._worker = QueueDrainWorker(queue=self._queue, file_write_fn=self._write_item_to_file)
        self._worker.start()

    def write_competition(self, entity_id: int, tick: int, scores: Tuple[Sequence[Any], Sequence[Any]], winner: Optional[Any]) -> None:
        """Build the record from the competition's lists and enqueue it. No file I/O here; never raises into the caller."""
        try:
            record = build_record(entity_id, tick, scores, winner)
            line = json.dumps(record.to_dict(), sort_keys=True)
            kinds = tuple(c.kind for c in record.candidates)
            self._queue.try_push(cast(Any, _GoalChoiceQueueItem(line=line, kinds=kinds)))  # the queue is typed for event envelopes; it only needs .severity
        except Exception:
            logger.exception("GoalChoiceTraceWriter.write_competition failed (non-fatal)")

    def _write_item_to_file(self, item: Any) -> None:  # a _GoalChoiceQueueItem; Any because the shared drain worker is typed for event envelopes
        if self._file is None:
            os.makedirs(os.path.dirname(self._path), exist_ok=True)
            self._file = open(self._path, "a", encoding="utf-8")
        self._file.write(item.line + "\n")
        self._file.flush()
        self._records_written += 1
        self._kinds_seen.update(item.kinds)

    def summary(self) -> Dict[str, Any]:
        """The counts written to goal_choice_trace_summary.json at close."""
        return {
            "schema_version": SCHEMA_VERSION,
            "records_written": self._records_written,
            "records_dropped": self._queue.dropped_count,
            "kinds_seen": sorted(self._kinds_seen),
        }

    def close(self) -> None:
        """Stop the worker, write whatever is still queued, close the file, write the summary. Idempotent."""
        if self._closed:
            return
        self._closed = True
        self._worker.stop()
        try:
            for item in self._queue.drain():
                self._write_item_to_file(item)
        except Exception:
            logger.exception("GoalChoiceTraceWriter.close final queue drain failed (non-fatal)")
        if self._file is not None:
            try:
                self._file.close()
            except Exception:
                logger.exception("GoalChoiceTraceWriter.close failed (non-fatal)")
            finally:
                self._file = None
        try:
            os.makedirs(os.path.dirname(self._summary_path), exist_ok=True)
            with open(self._summary_path, "w", encoding="utf-8") as fh:
                json.dump(self.summary(), fh, sort_keys=True)
        except Exception:
            logger.exception("GoalChoiceTraceWriter.close summary write failed (non-fatal)")

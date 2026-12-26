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
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple, cast

from src.core.active_goal_choice_trace import NotTaken
from src.core.reflex_id import PreemptedGoal, ReflexId, ReflexInput
from src.observability.cognition.goal_choice_trace import SCHEMA_VERSION, build_record
from src.observability.cognition.reflex_trace import (
    REFLEX_SCHEMA_VERSION,
    build_reflex_record,
    comparison_to_dict,
)
from src.observability.config import ObservabilityConfig
from src.observability.queue import (
    BoundedObservabilityQueue,
    PushStatus,
    QueueDrainWorker,
)

logger = logging.getLogger(__name__)

TRACE_FILE_NAME = "goal_choice_trace.jsonl"
SUMMARY_FILE_NAME = "goal_choice_trace_summary.json"
REFLEX_FILE_NAME = "reflex_trace.jsonl"
REFLEX_SUMMARY_FILE_NAME = "reflex_trace_summary.json"
# Per entity per tick, far more entries than the adventure trace: a larger floor for the bounded queue so a gate-world run does not
# overflow; the summary file still reports any drop.
MIN_QUEUE_SIZE = 100_000


@dataclass
class _GoalChoiceQueueItem:
    # Only to satisfy BoundedObservabilityQueue's shared severity interface (same convention as the decision trace writer).
    severity: str = "INFO"
    line: str = ""
    kinds: tuple[str, ...] = field(default_factory=tuple)
    reflex: bool = False  # routes the line to the reflex file


class GoalChoiceTraceWriter:
    """One instance per run. The file is opened lazily on the first write (append mode)."""

    def __init__(self, run_dir: str, max_queue_size: Optional[int] = None, goal_enabled: bool = True, reflex_enabled: bool = False) -> None:
        # Each record type checks its own flag (resolved once by the Kernel hook): a run with only OBS_REFLEX_TRACE on writes no goal records, and the reverse.
        self._goal_enabled = goal_enabled
        self._reflex_enabled = reflex_enabled
        self._reflex_path = os.path.join(run_dir, REFLEX_FILE_NAME)
        self._reflex_summary_path = os.path.join(run_dir, REFLEX_SUMMARY_FILE_NAME)
        self._reflex_file: Optional[Any] = None
        self._reflex_written = 0
        self._reflex_dropped = 0
        self._reflex_ids_seen: set[str] = set()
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

    def write_competition(self, entity_id: int, tick: int, scores: Tuple[Sequence[Any], Sequence[Any]], winner: Optional[Any], not_taken: NotTaken = NotTaken()) -> None:
        """Build the record from the competition's lists and enqueue it. No file I/O here; never raises into the caller."""
        if not self._goal_enabled:
            return
        try:
            record = build_record(entity_id, tick, scores, winner, not_taken)
            line = json.dumps(record.to_dict(), sort_keys=True)
            kinds = tuple(c.kind for c in record.candidates)
            self._queue.try_push(cast(Any, _GoalChoiceQueueItem(line=line, kinds=kinds)))  # the queue is typed for event envelopes; it only needs .severity
        except Exception:
            logger.exception("GoalChoiceTraceWriter.write_competition failed (non-fatal)")

    def write_reflex(
        self,
        tick: int,
        entity_id: int,
        reflex: ReflexId,
        inputs: Sequence[ReflexInput],
        preempted: PreemptedGoal = PreemptedGoal(),
    ) -> None:
        """Build one reflex record from already-computed values and enqueue it. No file I/O here; never raises into the caller; a drop changes no state."""
        if not self._reflex_enabled:
            return
        try:
            record = build_reflex_record(tick, entity_id, reflex, inputs, preempted)
            line = json.dumps(record.to_dict(), sort_keys=True)
            if self._queue.try_push(cast(Any, _GoalChoiceQueueItem(line=line, kinds=(reflex.value,), reflex=True))) is not PushStatus.SUCCESS:
                self._reflex_dropped += 1
        except Exception:
            logger.exception("GoalChoiceTraceWriter.write_reflex failed (non-fatal)")

    def write_comparison(self, row: Mapping[str, Any]) -> None:
        """Enqueue one comparison record into the reflex file. It names no reflex, so ``reflexes_seen`` does not change; never raises into the caller."""
        if not self._reflex_enabled:
            return
        try:
            line = json.dumps(comparison_to_dict(row), sort_keys=True)
            if self._queue.try_push(cast(Any, _GoalChoiceQueueItem(line=line, kinds=(), reflex=True))) is not PushStatus.SUCCESS:
                self._reflex_dropped += 1
        except Exception:
            logger.exception("GoalChoiceTraceWriter.write_comparison failed (non-fatal)")

    def _write_item_to_file(self, item: Any) -> None:  # a _GoalChoiceQueueItem; Any because the shared drain worker is typed for event envelopes
        if item.reflex:
            if self._reflex_file is None:
                os.makedirs(os.path.dirname(self._reflex_path), exist_ok=True)
                self._reflex_file = open(self._reflex_path, "a", encoding="utf-8")
            self._reflex_file.write(item.line + "\n")
            self._reflex_file.flush()
            self._reflex_written += 1
            self._reflex_ids_seen.update(item.kinds)
            return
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
            "records_dropped": self._queue.dropped_count - self._reflex_dropped,  # the queue is shared; reflex drops are counted in the reflex summary
            "kinds_seen": sorted(self._kinds_seen),
        }

    def reflex_summary(self) -> Dict[str, Any]:
        """The counts written to reflex_trace_summary.json at close (a drop count a reader can check a complete trace against)."""
        return {
            "schema_version": REFLEX_SCHEMA_VERSION,
            "records_written": self._reflex_written,
            "records_dropped": self._reflex_dropped,
            "reflexes_seen": sorted(self._reflex_ids_seen),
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
        if self._reflex_file is not None:
            try:
                self._reflex_file.close()
            except Exception:
                logger.exception("GoalChoiceTraceWriter.close reflex file close failed (non-fatal)")
            finally:
                self._reflex_file = None
        if self._file is not None:
            try:
                self._file.close()
            except Exception:
                logger.exception("GoalChoiceTraceWriter.close failed (non-fatal)")
            finally:
                self._file = None
        if self._goal_enabled:
            self._write_summary(self._summary_path, self.summary())
        if self._reflex_enabled:
            self._write_summary(self._reflex_summary_path, self.reflex_summary())

    @staticmethod
    def _write_summary(path: str, summary: Dict[str, Any]) -> None:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(summary, fh, sort_keys=True)
        except Exception:
            logger.exception("GoalChoiceTraceWriter.close summary write failed (non-fatal)")

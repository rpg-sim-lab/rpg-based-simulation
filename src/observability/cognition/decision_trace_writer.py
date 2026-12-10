"""
src/observability/cognition/decision_trace_writer.py
───────────────────────────────────────────────────────────────────────────────
Decision Trace Writer — Epic 2.2A.

Writes per-entity scored adventure route traces to decision_trace.jsonl in
LIGHT and above observability modes. Wired into AdventureGoalScorer.score()
(src/ai/goals/adventure_scorer.py) after AdventureDecisionService.decide()
completes -- relocated here from the now-deleted AdventureDecisionPhase.apply()
by TCK-20260811-DELETE-ADVENTURE-DECISION-PHASE. Does NOT modify execute_brain()
in any way.

Module-level singleton pattern (parallel to ObservabilityConfig) allows
injection from the Kernel without threading the writer through pipeline.refine().

Epic 2.2B extension: maintains a DecisionTraceIndex sidecar, updated on the
drain worker's cadence (crash recovery) and rebuilt on close (completeness).

TCK-20260702-OBSISO-TRACE-ASYNC: write_trace() is a bounded in-memory enqueue
only (hot-path safety contract §3). The actual decision_trace.jsonl write and
DecisionTraceIndex.append_entry() call happen off-path on a private
QueueDrainWorker, following the same per-instance queue+worker pattern as
EventRecorder. See docs/guidelines/intentional_divergences.md for the
resulting bounded crash-loss and queue-overflow-drop windows.
"""
from __future__ import annotations

import json
import os
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.core.active_goal_choice_trace import set_active_goal_choice_writer
from src.observability.active_decision_trace import get_active_writer, set_active_writer  # noqa: F401  (re-export)
from src.observability.cognition.goal_choice_trace_writer import GoalChoiceTraceWriter
from src.observability.config import ObservabilityConfig
from src.observability.cognition.tick_index import DecisionTraceIndex
from src.observability.queue import BoundedObservabilityQueue, QueueDrainWorker

logger = logging.getLogger(__name__)


@dataclass
class _DecisionTraceQueueItem:
    # Decision-trace entries carry no real priority semantics; this constant value exists
    # only to satisfy BoundedObservabilityQueue's shared severity-eviction interface.
    severity: str = "INFO"
    entry: Dict[str, Any] = field(default_factory=dict)


# The run-scoped active-writer slot lives in a dependency-free module so the adventure
# scorer can read it without loading this package (OFF-mode import isolation). Re-exported.


class DecisionTraceWriter:
    """
    Writes per-entity scored route traces to decision_trace.jsonl in LIGHT+ modes.

    Lifecycle: one instance per run, created by the Kernel alongside the
    cognition recorder. File is opened lazily on first write (append mode)
    so an empty file is never created for runs with no eligible heroes.
    """

    def __init__(self, run_dir: str) -> None:
        self._path = os.path.join(run_dir, "decision_trace.jsonl")
        self._file = None
        self._index = DecisionTraceIndex(run_dir)
        # Cache of top-3 goal scores per entity from the most recent write_trace() call.
        # Schema: {entity_id: [{"goal_id": str, "score": float, "rank": int}, ...]}
        self._latest_goal_scores: Dict[int, List[Dict[str, Any]]] = {}

        self._queue = BoundedObservabilityQueue(max_size=ObservabilityConfig.get_max_queue_size())
        self._worker = QueueDrainWorker(queue=self._queue, file_write_fn=self._write_entry_to_file)
        self._worker.start()

    def _ensure_open(self) -> None:
        if self._file is None:
            os.makedirs(os.path.dirname(self._path), exist_ok=True)
            self._file = open(self._path, "a", encoding="utf-8")

    def write_trace(
        self,
        entity_id: int,
        tick: int,
        scored_routes: List[Any],
    ) -> None:
        """
        Write top-5 scored routes for one entity at one tick.

        scored_routes is a list of AdventureRouteOption instances (already scored).
        The selected route is the best valid option (the one decide() picks); blocked options follow the valid ones and are flagged blocked.
        Silently no-ops if OBS_DECISION_TRACE flag is disabled.
        """
        if not ObservabilityConfig.is_decision_trace_enabled():
            return

        if not scored_routes:
            return

        try:
            # The winner is what AdventureDecisionService.decide() picks: the best VALID option (no blockers), by
            # (score, confidence, expected_benefit) descending (service.py, "Sort candidates to find the best selection"). Blocked options
            # are never the winner or a runner-up; they follow the valid ones, by score, flagged blocked. When every option is blocked
            # decide() falls back to DEFER_WITH_REASON, so no route is selected. (Before TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-
            # ITS-RUNNERS-UP the writer ranked all options by score alone, so a blocked option could be called the winner.)
            valid_routes = [r for r in scored_routes if not getattr(r, "blockers", ())]
            blocked_routes = [r for r in scored_routes if getattr(r, "blockers", ())]
            valid_routes.sort(
                key=lambda r: (r.score, getattr(r, "confidence", 0.0), getattr(r, "expected_benefit", 0.0)),
                reverse=True,
            )
            blocked_routes.sort(key=lambda r: r.score, reverse=True)
            ordered_routes = valid_routes + blocked_routes

            # Build top-3 goal-score list (winner + up to 2 runner-ups), valid options only.
            top3 = valid_routes[:3]
            goal_scores_list: List[Dict[str, Any]] = [
                {
                    "goal_id": r.family.value if hasattr(r.family, "value") else str(r.family),
                    "score": r.score,
                    "rank": i + 1,
                }
                for i, r in enumerate(top3)
            ]
            # Cache for EntityInspector queries between ticks.
            self._latest_goal_scores[entity_id] = goal_scores_list

            source_goal_score: Optional[float] = valid_routes[0].score if valid_routes else None
            # Runner-up scores are ranks 2 and 3 only (winner is captured in source_goal_score).
            runner_up_scores = goal_scores_list[1:]

            routes_payload = []
            for idx, r in enumerate(ordered_routes[:5]):
                routes_payload.append({
                    "route_kind": r.family.value if hasattr(r.family, "value") else str(r.family),
                    "score": r.score,
                    "urgency": getattr(r, "urgency", 0.0),
                    "benefit": getattr(r, "benefit_score", 0.0),
                    "personality_bias": getattr(r, "personality_bias", 0.0),
                    "confidence_bonus": getattr(r, "confidence_bonus", 0.0),
                    "risk_penalty": getattr(r, "risk_penalty", 0.0),
                    "blocker_penalty": getattr(r, "blocker_penalty", 0.0),
                    "selected": bool(valid_routes) and idx == 0,
                    "blocked": idx >= len(valid_routes),
                })
            entry = {
                "entity_id": entity_id,
                "tick": tick,
                "source_goal_score": source_goal_score,
                "runner_up_scores": runner_up_scores,
                "routes": routes_payload,
            }
            self._queue.try_push(_DecisionTraceQueueItem(entry=entry))
        except Exception:
            logger.exception("DecisionTraceWriter.write_trace failed (non-fatal)")

    def _write_entry_to_file(self, item: "_DecisionTraceQueueItem") -> None:
        self._ensure_open()
        offset = self._file.tell()
        self._file.write(json.dumps(item.entry) + "\n")
        self._file.flush()
        self._index.append_entry(item.entry["tick"], offset)

    def get_latest_goal_scores(self, entity_id: int) -> List[Dict[str, Any]]:
        """
        Return the top-3 goal scores from the most recent write_trace() call for
        the given entity.  Each entry: {"goal_id": str, "score": float, "rank": int}.
        Returns [] if no tick has been written yet for this entity.
        """
        return self._latest_goal_scores.get(entity_id, [])

    def close(self) -> None:
        """Stop the drain worker, flush remaining queued entries, close the file, rebuild the index sidecar."""
        if getattr(self, "_worker", None):
            self._worker.stop()

        try:
            remaining = self._queue.drain()
            for item in remaining:
                self._write_entry_to_file(item)
        except Exception:
            logger.exception("DecisionTraceWriter.close final queue drain failed (non-fatal)")

        if self._file is not None:
            try:
                self._file.close()
            except Exception:
                logger.exception("DecisionTraceWriter.close failed (non-fatal)")
            finally:
                self._file = None

        # Rebuild the index from the completed file to ensure a clean, complete sidecar
        # even if any incremental append_entry calls were missed during the run.
        try:
            self._index.rebuild()
        except Exception:
            logger.exception("DecisionTraceWriter.close index rebuild failed (non-fatal)")


def start_goal_choice_trace(run_dir: Optional[str]) -> Optional[GoalChoiceTraceWriter]:
    """Kernel start-up hook for the goal-choice trace (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP).

    Always sets the run-scoped slot: to a new writer when the ``OBS_GOAL_CHOICE_TRACE`` flag is on and the run has a directory, otherwise to
    None, so a writer a Kernel that was never shut down left behind is not reused. Lives next to the decision trace writer because the Kernel
    already imports its trace sinks from this module, and only when observability is on."""
    goal_on = ObservabilityConfig.is_goal_choice_trace_enabled()
    reflex_on = ObservabilityConfig.is_reflex_trace_enabled()  # a second record type with its own flag (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED)
    writer = GoalChoiceTraceWriter(run_dir=run_dir, goal_enabled=goal_on, reflex_enabled=reflex_on) if run_dir and (goal_on or reflex_on) else None
    set_active_goal_choice_writer(writer)
    return writer


def stop_goal_choice_trace(writer: Optional[GoalChoiceTraceWriter]) -> int:
    """Kernel shutdown hook: close the writer (never raises), clear the slot, return how many workers were stopped (1, or 0 with no writer)."""
    set_active_goal_choice_writer(None)
    if writer is None:
        return 0
    try:
        writer.close()
    except Exception:
        logger.exception("GoalChoiceTraceWriter.close() failed during shutdown (non-fatal)")
    return 1

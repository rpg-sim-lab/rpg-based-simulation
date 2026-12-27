"""
src/core/active_goal_choice_trace.py
───────────────────────────────────────────────────────────────────────────────
Run-scoped slot for the active goal-choice trace writer (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP).

Dependency-free on purpose (it lives in ``src.core``, the lowest layer, so the strategic system and the engine can both reach it without an
upward import): it imports nothing from ``src.observability``. The strategic competition (``StrategicIntelligenceSystem.evaluate_strategic_intent``) reads the slot
once per evaluation in every run, so holding it next to the writer would make every run, including an OFF-mode run, load the
cognition package. The Kernel sets the slot at run start (only when the ``OBS_GOAL_CHOICE_TRACE`` flag is on) and clears it at
run end; the competition only reads it. With the flag off the slot stays None and the read is the whole cost.
"""
from __future__ import annotations

from typing import Any, NamedTuple, Optional, Sequence

# The tier-5 winner floor: the first candidate at or above this utility that also has a target wins the goal competition in
# StrategicIntelligenceSystem.evaluate_strategic_intent. Named here so the competition and the goal-choice trace read one number.
TIER5_WINNER_UTILITY_FLOOR: float = 20.0


class NotTaken(NamedTuple):
    """Candidates that qualified but could not win with every project place taken: left out for lack of a place, or already served by the current project."""

    no_free_place: Sequence[Any] = ()
    served_by_current: Sequence[Any] = ()


EVERY_CANDIDATE_OPEN = NotTaken()


# Typed loosely (Any): the slot only ever holds a GoalChoiceTraceWriter (or None).
_active_writer: Optional[Any] = None


def set_active_goal_choice_writer(writer: Optional[Any]) -> None:
    """Register (or clear) the run-scoped GoalChoiceTraceWriter."""
    global _active_writer
    _active_writer = writer


def get_active_goal_choice_writer() -> Optional[Any]:
    """Return the currently active GoalChoiceTraceWriter, or None."""
    return _active_writer

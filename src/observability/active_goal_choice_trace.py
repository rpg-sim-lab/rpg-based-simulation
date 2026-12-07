"""
src/observability/active_goal_choice_trace.py
───────────────────────────────────────────────────────────────────────────────
Run-scoped slot for the active goal-choice trace writer (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP).

Dependency-free on purpose, like ``active_decision_trace``: it imports nothing from ``src.observability.cognition`` or
``src.observability.queue``. The strategic competition (``StrategicIntelligenceSystem.evaluate_strategic_intent``) reads the slot
once per evaluation in every run, so holding it next to the writer would make every run, including an OFF-mode run, load the
cognition package. The Kernel sets the slot at run start (only when the ``OBS_GOAL_CHOICE_TRACE`` flag is on) and clears it at
run end; the competition only reads it. With the flag off the slot stays None and the read is the whole cost.
"""
from __future__ import annotations

from typing import Any, Optional

# Typed loosely (Any): the slot only ever holds a GoalChoiceTraceWriter (or None).
_active_writer: Optional[Any] = None


def set_active_goal_choice_writer(writer: Optional[Any]) -> None:
    """Register (or clear) the run-scoped GoalChoiceTraceWriter."""
    global _active_writer
    _active_writer = writer


def get_active_goal_choice_writer() -> Optional[Any]:
    """Return the currently active GoalChoiceTraceWriter, or None."""
    return _active_writer

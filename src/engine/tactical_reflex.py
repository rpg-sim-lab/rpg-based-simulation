"""
src/engine/tactical_reflex.py
───────────────────────────────────────────────────────────────────────────────
Names a reflex firing, and a comparison, for the trace (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED).

``note_reflex`` is a pure pass-through: it returns the update it was given, unchanged. With ``OBS_REFLEX_TRACE`` off the run-scoped slot is
empty and the whole cost is one global read. It reads only ``state.tick`` (the worker path passes a packet, not the full state) and the entity's
current project; it draws no random number, reads no clock and mutates nothing. A failing writer never reaches the caller.
The engine reaches the writer through the ``src.core`` slot only (it must not import ``src.observability``).
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Sequence, TypeVar

from src.core.active_goal_choice_trace import get_active_goal_choice_writer
from src.core.reflex_id import PreemptedGoal, ReflexId, ReflexInput

logger = logging.getLogger(__name__)

_T = TypeVar("_T")


def note_reflex(state: Any, entity: Any, reflex: ReflexId, inputs: Sequence[ReflexInput], update: _T) -> _T:
    """Record that ``reflex`` set ``update`` for ``entity`` and return ``update`` unchanged. ``inputs`` are the values the gate used."""
    writer = get_active_goal_choice_writer()
    if writer is None:
        return update
    try:
        strat = entity.strategic
        project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
        kind = None if project is None else str(getattr(project.kind, "value", project.kind))
        writer.write_reflex(state.tick, entity.id, reflex, inputs, PreemptedGoal(kind, strat.current_project_id))
    except Exception:
        logger.exception("note_reflex failed (non-fatal)")
    return update


def note_comparison(build_row: Callable[[], Dict[str, Any]]) -> None:
    """Record the one row of a comparison. ``build_row`` is called only when a writer is there; a failing build or writer never reaches the caller."""
    writer = get_active_goal_choice_writer()
    if writer is None:
        return
    try:
        writer.write_comparison(build_row())
    except Exception:
        logger.exception("note_comparison failed (non-fatal)")

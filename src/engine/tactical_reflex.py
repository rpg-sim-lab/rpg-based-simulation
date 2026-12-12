"""
src/engine/tactical_reflex.py
───────────────────────────────────────────────────────────────────────────────
Names a reflex firing for the trace (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED).

``note_reflex`` is a pure pass-through: it returns the update it was given, unchanged. With ``OBS_REFLEX_TRACE`` off the run-scoped slot is
empty and the whole cost is one global read. It reads only ``state.tick`` (the worker path passes a packet, not the full state) and the entity's
current project; it draws no random number, reads no clock and mutates nothing. A failing writer never reaches the caller.
The engine reaches the writer through the ``src.core`` slot only (it must not import ``src.observability``).
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Sequence, Tuple, TypeVar

from src.core.active_goal_choice_trace import get_active_goal_choice_writer
from src.core.reflex_id import PreemptedGoal, ReflexGate, ReflexId, ReflexInput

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


# The stored ``reason`` of each emission whose builder can produce several reflexes (the avoid pair; the notice-and-decide postures) -> its reflex.
REASON_TO_REFLEX: Dict[str, ReflexId] = {
    "FLEE_THREAT": ReflexId.FLEE_THREAT,
    "KEEP_DISTANCE": ReflexId.KEEP_DISTANCE,
    "KEEP_WALKING": ReflexId.KEEP_WALKING,
    "WATCH_HOSTILE": ReflexId.WATCH_HOSTILE,
    "AVOID_NO_ROUTE": ReflexId.AVOID_NO_ROUTE,
    "AVOID_HOSTILE": ReflexId.AVOID_HOSTILE,
}


def reflex_gate_of_reason(update: Any, default: ReflexId, inputs: Tuple[ReflexInput, ...]) -> ReflexGate:
    """The gate for an emission whose builder can produce several reflexes: the reflex its stored ``reason`` names (``REASON_TO_REFLEX``), ``default`` for a stand with no task
    (no reason), and ``UNMAPPED_REASON`` with the raw reason added to the inputs for a reason the table does not know, so a gap shows in the trace instead of being relabelled.
    A test pins that every reason those builders can produce is in the table."""
    task = getattr(update, "task", None)
    reason = (getattr(task, "payload_set", None) or {}).get("reason")
    if reason is None:
        return ReflexGate(default, inputs)
    mapped = REASON_TO_REFLEX.get(reason)
    if mapped is None:
        return ReflexGate(ReflexId.UNMAPPED_REASON, inputs + (ReflexInput("raw_reason", str(reason)),))
    return ReflexGate(mapped, inputs)

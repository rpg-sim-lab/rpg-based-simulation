"""
src/observability/cognition/reflex_trace.py
───────────────────────────────────────────────────────────────────────────────
Typed record of one reflex firing, and the record of one comparison (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED).

One ``ReflexRecord`` per time a fixed rule in the tactical pass sets an entity's action before, or instead of, the goal competition.
Report-only: it holds the numbers the gate already used, copied from values the engine passes in; it never reads the clock, draws random
numbers or touches simulation state. ``preempted_goal`` is what the body held (kind and project id of the current project), not the result of a new
competition. Contract: docs/observability/goal_choice_trace_contract.md ("Reflex records").
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Sequence, Tuple

from src.core.reflex_id import REFLEX_CLASS, PreemptedGoal, ReflexId, ReflexInput

SCHEMA_VERSION = 1
REFLEX_SCHEMA_VERSION = SCHEMA_VERSION  # the name the writer imports: it also imports the goal trace's SCHEMA_VERSION
_ROUND = 4


def input_to_dict(item: ReflexInput) -> Dict[str, Any]:
    """JSON-ready form of one gate value; a float value is rounded to four places."""
    value = round(item.value, _ROUND) if isinstance(item.value, float) else item.value
    return {"name": item.name, "value": value, "threshold": item.threshold, "op": item.op}


@dataclass(frozen=True)
class ReflexRecord:
    """One reflex firing: who, when, which reflex, the gate values it used, and what goal the body held."""

    tick: int
    entity_id: int
    reflex: ReflexId
    inputs: Tuple[ReflexInput, ...]
    preempted: PreemptedGoal
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        """JSON-ready form of the record (``preempted_goal`` is null when no project was held)."""
        preempted = None if self.preempted.kind is None and self.preempted.project_id is None else {"kind": self.preempted.kind, "project_id": self.preempted.project_id}
        return {
            "schema_version": self.schema_version,
            "tick": self.tick,
            "entity_id": self.entity_id,
            "reflex": self.reflex.value,
            "reflex_class": REFLEX_CLASS[self.reflex].value,
            "inputs": [input_to_dict(i) for i in self.inputs],
            "preempted_goal": preempted,
        }


def build_reflex_record(tick: int, entity_id: int, reflex: ReflexId, inputs: Sequence[ReflexInput], preempted: PreemptedGoal = PreemptedGoal()) -> ReflexRecord:
    """Build the record from values already computed by the caller (read only)."""
    return ReflexRecord(tick=tick, entity_id=entity_id, reflex=reflex, inputs=tuple(inputs), preempted=preempted)


def comparison_to_dict(row: Mapping[str, Any]) -> Dict[str, Any]:
    """JSON-ready record of one comparison: the engine's row, marked as ``record: comparison``."""
    return {**row, "schema_version": SCHEMA_VERSION, "record": "comparison"}

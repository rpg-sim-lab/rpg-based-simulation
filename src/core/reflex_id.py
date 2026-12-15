"""
src/core/reflex_id.py
───────────────────────────────────────────────────────────────────────────────
Typed ids of the fixed reflex paths in the tactical pass (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED).

A reflex is a rule that sets an entity's action before, or instead of, the goal competition. The inventory (one row per path,
with its gate and its constants) is the source of this list: ``agent-working/stored_artifacts/<ticket>/reflex_paths_inventory.md``.
Dependency-free on purpose (``src.core``, the lowest layer): the engine names a reflex, the observability writer records it.
Naming a reflex changes nothing: the trace is report-only.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional, Tuple


class ReflexClass(str, Enum):
    """Coarse group of a reflex, for readers of the trace."""

    SURVIVAL_OVERRIDE = "survival_override"  # collapse, goal hold, rest and eat in place
    FLIGHT = "flight"  # retreat, flee, keep distance, avoid
    GROUP_DUTY = "group_duty"  # contract guard, regroup, guarding an ally
    COMBAT_POSITIONING = "combat_positioning"  # cover, bracketing, intercept, chokepoint, kiting
    COMBAT_ENGAGE = "combat_engage"  # attack, skill, held swing, pursuit
    OBJECTIVE_STEP = "objective_step"  # walking the current objective, need-first steps
    UNMAPPED = "unmapped"  # a stored reason the engine has no reflex for (a table gap; its raw reason is in the record's inputs)


class ReflexId(str, Enum):
    """One member per reflex path. Where a path stores a ``reason`` string, the member name matches it."""

    COLLAPSE = "COLLAPSE"
    GOAL_HYSTERESIS_HOLD = "GOAL_HYSTERESIS_HOLD"
    PANIC_RETREAT = "PANIC_RETREAT"
    LOW_HP_RETREAT = "LOW_HP_RETREAT"  # stores reason PANIC_RETREAT too, but is a separate gate
    LEASH_RETURN = "LEASH_RETURN"
    SAFETY_PRESSURE_RETREAT = "SAFETY_PRESSURE_RETREAT"
    FLEE_THREAT = "FLEE_THREAT"
    KEEP_DISTANCE = "KEEP_DISTANCE"
    REST_IN_PLACE = "REST_IN_PLACE"
    EAT_CARRIED = "EAT_CARRIED"
    EAT_AT_CORPSE = "EAT_AT_CORPSE"
    NEED_FIRST_OBJECTIVE = "NEED_FIRST_OBJECTIVE"
    NEED_FIRST_WAIT = "NEED_FIRST_WAIT"
    OBJECTIVE_STEP = "OBJECTIVE_STEP"
    CONTRACT_OBLIGATION_GUARD = "CONTRACT_OBLIGATION_GUARD"
    REGROUP = "REGROUP"
    STALEMATE_BREAK = "STALEMATE_BREAK"
    KEEP_WALKING = "KEEP_WALKING"
    AWAIT_QUARRY = "AWAIT_QUARRY"  # 2.270: an approach that does not close: let the quarry come
    WATCH_HOSTILE = "WATCH_HOSTILE"
    AVOID_HOSTILE = "AVOID_HOSTILE"
    AVOID_NO_ROUTE = "AVOID_NO_ROUTE"
    SEEK_COVER = "SEEK_COVER"
    BRACKETING = "BRACKETING"
    GUARDING_ALLY = "GUARDING_ALLY"
    INTERCEPTING = "INTERCEPTING"
    HOLD_CHOKEPOINT = "HOLD_CHOKEPOINT"
    KITING = "KITING"
    PURSUIT_BLOCKED_KITE = "PURSUIT_BLOCKED_KITE"
    ATTACK_ENGAGE = "ATTACK_ENGAGE"
    SKILL_ENGAGE = "SKILL_ENGAGE"
    HOLD_BETWEEN_BLOWS = "HOLD_BETWEEN_BLOWS"
    PURSUIT = "PURSUIT"
    FLIGHT_WITHHELD_FELT_LETHAL = "FLIGHT_WITHHELD_FELT_LETHAL"  # the free-swing guard overrode a flight
    UNMAPPED_REASON = "UNMAPPED_REASON"  # a builder stored a reason with no entry in the reason table: the miss is visible, never relabelled


REFLEX_CLASS: dict[ReflexId, ReflexClass] = {
    ReflexId.COLLAPSE: ReflexClass.SURVIVAL_OVERRIDE,
    ReflexId.GOAL_HYSTERESIS_HOLD: ReflexClass.SURVIVAL_OVERRIDE,
    ReflexId.REST_IN_PLACE: ReflexClass.SURVIVAL_OVERRIDE,
    ReflexId.EAT_CARRIED: ReflexClass.SURVIVAL_OVERRIDE,
    ReflexId.EAT_AT_CORPSE: ReflexClass.SURVIVAL_OVERRIDE,
    ReflexId.PANIC_RETREAT: ReflexClass.FLIGHT,
    ReflexId.LOW_HP_RETREAT: ReflexClass.FLIGHT,
    ReflexId.LEASH_RETURN: ReflexClass.FLIGHT,
    ReflexId.SAFETY_PRESSURE_RETREAT: ReflexClass.FLIGHT,
    ReflexId.FLEE_THREAT: ReflexClass.FLIGHT,
    ReflexId.KEEP_DISTANCE: ReflexClass.FLIGHT,
    ReflexId.AVOID_HOSTILE: ReflexClass.FLIGHT,
    ReflexId.AVOID_NO_ROUTE: ReflexClass.FLIGHT,
    ReflexId.FLIGHT_WITHHELD_FELT_LETHAL: ReflexClass.FLIGHT,
    ReflexId.CONTRACT_OBLIGATION_GUARD: ReflexClass.GROUP_DUTY,
    ReflexId.REGROUP: ReflexClass.GROUP_DUTY,
    ReflexId.GUARDING_ALLY: ReflexClass.GROUP_DUTY,
    ReflexId.SEEK_COVER: ReflexClass.COMBAT_POSITIONING,
    ReflexId.BRACKETING: ReflexClass.COMBAT_POSITIONING,
    ReflexId.INTERCEPTING: ReflexClass.COMBAT_POSITIONING,
    ReflexId.HOLD_CHOKEPOINT: ReflexClass.COMBAT_POSITIONING,
    ReflexId.KITING: ReflexClass.COMBAT_POSITIONING,
    ReflexId.STALEMATE_BREAK: ReflexClass.COMBAT_POSITIONING,
    ReflexId.WATCH_HOSTILE: ReflexClass.COMBAT_POSITIONING,
    ReflexId.AWAIT_QUARRY: ReflexClass.COMBAT_POSITIONING,
    ReflexId.PURSUIT_BLOCKED_KITE: ReflexClass.COMBAT_POSITIONING,
    ReflexId.ATTACK_ENGAGE: ReflexClass.COMBAT_ENGAGE,
    ReflexId.SKILL_ENGAGE: ReflexClass.COMBAT_ENGAGE,
    ReflexId.HOLD_BETWEEN_BLOWS: ReflexClass.COMBAT_ENGAGE,
    ReflexId.PURSUIT: ReflexClass.COMBAT_ENGAGE,
    ReflexId.NEED_FIRST_OBJECTIVE: ReflexClass.OBJECTIVE_STEP,
    ReflexId.NEED_FIRST_WAIT: ReflexClass.OBJECTIVE_STEP,
    ReflexId.OBJECTIVE_STEP: ReflexClass.OBJECTIVE_STEP,
    ReflexId.KEEP_WALKING: ReflexClass.OBJECTIVE_STEP,
    ReflexId.UNMAPPED_REASON: ReflexClass.UNMAPPED,
}


@dataclass(frozen=True)
class ReflexInput:
    """One gate value as the gate saw it: ``name`` against ``threshold`` with ``op`` (both None for a plain fact such as a flag or a count)."""

    name: str
    value: Any
    threshold: Optional[float] = None
    op: Optional[str] = None


@dataclass(frozen=True)
class PreemptedGoal:
    """What the body held when a reflex fired: the kind and id of its current project (both None when it held none). Not the result of a new competition."""

    kind: Optional[str] = None
    project_id: Optional[str] = None


@dataclass(frozen=True)
class ReflexGate:
    """What a flight site tells the free-swing guard to record when the flight stands: the reflex (None for the site's own) and the gate values used."""

    reflex: Optional[ReflexId] = None
    inputs: Tuple[ReflexInput, ...] = ()

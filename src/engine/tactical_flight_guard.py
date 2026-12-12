"""A flight weighs the free swing it would take (TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE, divergence 2.202).

Leaving melee gives every engaged hostile a free swing (COMB-009). A subject does not flee into a blow it has felt and knows will finish it: when the last
blow it took, from a hostile still engaged with it, is at least its remaining health, the flight is withheld and the subject answers that hostile instead
(CONFLICT-04). It knows only what it has felt: no hostile's stats, and a hostile that has not hit it is not assumed lethal.

A pure builder: reads the entity and the decision's already-chosen update, writes nothing.
"""
from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple, overload

from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import ungated_purpose
from src.core.reflex_id import ReflexGate, ReflexId, ReflexInput
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.felt_swing import felt_lethal_attacker
from src.engine.hostility import source_identity
from src.engine.legality import LegalityServiceV2
from src.engine.movement import is_evasive_flight, live_action_style
from src.engine.tactical_hold import held_swing_update
from src.engine.tactical_reflex import note_reflex

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


class FlightSite(str, Enum):
    """The tactical emission a flight came from. A label for the caller and for counting; never stored in state. Two sites share PANIC_RETREAT."""
    PANIC_RETREAT = "PANIC_RETREAT"
    SAFETY_PRESSURE_RETREAT = "SAFETY_PRESSURE_RETREAT"
    LOW_HP_RETREAT = "LOW_HP_RETREAT"
    LEASH_RETURN = "LEASH_RETURN"
    AVOID_HOSTILE = "AVOID_HOSTILE"
    FLEE_THREAT = "FLEE_THREAT"


def _flight_reason(entity: "EntityState", update: EntityUpdate) -> Optional[str]:
    """The ``reason`` of the flight the update issues, when it issues one from ``FLIGHT_REASONS`` and steps off the subject's tile; None otherwise.
    A flight held on the subject's own tile gives no free swing."""
    task = update.task
    if task is None or task.payload_set is None:
        return None
    target = task.payload_set.get("target_position")
    if target is not None and tuple(target) == tuple(entity.navigation.position):
        return None
    reason = task.payload_set.get("reason")
    return reason if reason in MovementCandidateSelector.FLIGHT_REASONS else None


@overload
def flight_weighs_free_swing(state: "AuthoritativeState", entity: "EntityState", update: EntityUpdate, site: FlightSite, gate: ReflexGate = ReflexGate()) -> EntityUpdate: ...
@overload
def flight_weighs_free_swing(state: "AuthoritativeState", entity: "EntityState", update: None, site: FlightSite, gate: ReflexGate = ReflexGate()) -> None: ...
def flight_weighs_free_swing(
    state: "AuthoritativeState", entity: "EntityState", update: Optional[EntityUpdate], site: FlightSite,
    gate: ReflexGate = ReflexGate(),
) -> Optional[EntityUpdate]:
    """``update`` unchanged, or the engagement response when ``update`` is a flight into a free swing the subject knows is lethal.

    Response toward the felt attacker, in CONFLICT-04's own order and never falling through: ATTACK when legal at full readiness, else the held swing
    (HOLD_BETWEEN_BLOWS), else hold on the subject's own tile in RETREAT mode with no task (the LOW-HP shape). An evasive retreat is unaffected: the free
    swing cannot reach it (movement.py).

    The reflex trace gets exactly one record per call, after the decision: the flight's own reflex (``gate.reflex``, default the site's) with the caller's gate inputs (``gate.inputs``) when the
    flight stands, or FLIGHT_WITHHELD_FELT_LETHAL (the proposed flight and the felt attacker in its inputs) when it was overridden.
    """
    if update is None:
        return None
    result, attacker_id = _weigh_free_swing(state, entity, update, site)
    flight = gate.reflex or ReflexId(site.value)
    if result is update:
        return note_reflex(state, entity, flight, gate.inputs, result)
    withheld = (ReflexInput("proposed_flight", flight.value), ReflexInput("flight_site", site.value), ReflexInput("felt_lethal_attacker_id", attacker_id))
    return note_reflex(state, entity, ReflexId.FLIGHT_WITHHELD_FELT_LETHAL, withheld, result)


def _weigh_free_swing(state: "AuthoritativeState", entity: "EntityState", update: EntityUpdate, site: FlightSite) -> Tuple[EntityUpdate, Optional[int]]:
    """(the update to take, the felt attacker's id when the flight was overridden); the update itself, unchanged, when the flight stands."""
    if _flight_reason(entity, update) is None:
        return update, None
    if is_evasive_flight(MovementMode.RETREAT, live_action_style(entity, state)):
        return update, None
    attacker = felt_lethal_attacker(state, entity)
    if attacker is None:
        return update, None
    carried: Dict[str, Any] = {"stale_ticks": 0, "recent_positions": [], "target_identity_source": source_identity(entity)[1]}
    if entity.combat.readiness >= 100.0 and LegalityServiceV2.verify_attack_legality(entity, attacker, state)[0]:
        return EntityUpdate(
            entity_id=entity.id,
            strategic=update.strategic,
            navigation=NavigationUpdate(target_clear=True),
            task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": attacker.id, **carried}),
        ), attacker.id
    held = held_swing_update(state, entity, attacker, update.strategic, carried)
    if held is not None:
        return held, attacker.id
    return EntityUpdate(
        entity_id=entity.id,
        strategic=update.strategic,
        navigation=NavigationUpdate(target_set=entity.navigation.position, movement_mode_set=MovementMode.RETREAT, target_purpose_set=ungated_purpose(entity, MovementMode.RETREAT), target_gated_set=False),
    ), attacker.id

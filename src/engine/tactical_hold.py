"""CONFLICT-04 tactical emissions: the held swing between blows and the stalemate-break wander.

Pure builders of ``EntityUpdate``; they read the acting entity and the decision's already-chosen values and write nothing
(``docs/engine/contracts/tactical_contract.md`` section 5).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

from src.content.blow_settings import full_readiness
from src.content.skills import skill_row
from src.core.busy import foe_of
from src.core.enums import ReasonCode
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose, purpose_of
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.legality import LegalityServiceV2
from src.engine.perceived_neighbours import uncapped_perceived
from src.engine.rpg_depth import LeashService
from src.engine.tile_distance import manhattan_tile_distance
from src.strategy.destination_suppression import (
    propose_target,  # F2 v2.2 D2: the one proposal point of a place target
)

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


def in_swing_reach(state: "AuthoritativeState", entity: "EntityState", target: "EntityState", reach: Optional[float] = None) -> bool:
    """``target`` stands in attack reach (``reach``: a skill's range, else the body's own): a blow or a held swing needs no step."""
    distance = manhattan_tile_distance(entity.navigation.position, target.navigation.position)
    return LegalityServiceV2.in_attack_reach(distance, LegalityServiceV2.effective_attack_range(entity, state, reach))


def just_left_swing_reach(state: "AuthoritativeState", entity: "EntityState", target: "EntityState") -> bool:
    """``target`` stepped on the previous tick from a tile in attack reach: a quarry that a pursuit had reached, or a blow was waiting for, and that walked off."""
    before = target.navigation.last_position
    if before is None or target.navigation.last_moved_tick != state.tick - 1:
        return False
    distance = manhattan_tile_distance(entity.navigation.position, before)
    return LegalityServiceV2.in_attack_reach(distance, LegalityServiceV2.effective_attack_range(entity, state))


def just_came_into_swing_reach(state: "AuthoritativeState", entity: "EntityState", target: "EntityState") -> bool:
    """``target`` stands in attack reach and did not before the steps of the previous tick (the subject's, the target's or both): a chase that has just arrived.
    Read from the last position and the tick of the last move of both bodies; when neither stepped there is no change."""
    if not in_swing_reach(state, entity, target):
        return False
    before = [body.navigation.last_position if body.navigation.last_position is not None and body.navigation.last_moved_tick == state.tick - 1
              else body.navigation.position for body in (entity, target)]
    distance = manhattan_tile_distance(before[0], before[1])
    return not LegalityServiceV2.in_attack_reach(distance, LegalityServiceV2.effective_attack_range(entity, state))


def swing_target_left(state: "AuthoritativeState", entity: "EntityState") -> bool:
    """True for a held attack or skill waiting on readiness whose target no longer stands in its reach (the attack's or the skill's range), or is not
    perceived (gone, dead or out of its senses). Such a swing cannot land when readiness is back, so it is no wait: the body chooses again."""
    payload = entity.task.payload
    if payload.get("action") not in ("ATTACK", "SKILL") or payload.get("reason") != ReasonCode.INSUFFICIENT_READINESS.value:
        return False
    if payload.get("outcome") != "FAILURE":
        return False
    target_id = payload.get("target_id")
    target = next((body for body in uncapped_perceived(entity, state) if body.id == target_id), None)
    if target is None or not target.combat.alive:
        return True
    skill_id = payload.get("skill_id")
    skill = skill_row(skill_id) if isinstance(skill_id, str) and payload.get("action") == "SKILL" else None
    return not in_swing_reach(state, entity, target, None if skill is None else skill.range)


def held_swing_update(
    state: "AuthoritativeState",
    entity: "EntityState",
    target: "EntityState",
    strat_up: Any,
    carried: Dict[str, Any],
) -> Optional[EntityUpdate]:
    """A queued blow with reason ``HOLD_BETWEEN_BLOWS`` when the target is in its reach and only readiness is missing, else None. The blow is the plain ATTACK unless ``carried`` holds a
    chosen skill's ``action`` and ``skill_id`` (``Blow.order``), whose own range then counts.

    The scheduler skips a non-brain entity whose readiness bar is not full, so the swing lands when readiness is back and the entity never
    steps off adjacency. Legality is checked without the readiness bar so any other illegality (permission, line of sight) still pursues.
    """
    skill = skill_row(carried["skill_id"]) if "skill_id" in carried else None
    reach = None if skill is None else skill.range
    if not in_swing_reach(state, entity, target, reach):
        return None
    if entity.combat.readiness >= full_readiness():
        return None
    if not LegalityServiceV2.verify_attack_legality(entity, target, state, ignore_readiness=True, reach=reach)[0]:
        return None
    payload: Dict[str, Any] = {
        "action": "ATTACK",
        "reason": "HOLD_BETWEEN_BLOWS",
        "target_id": target.id,
        **carried,
        "stale_ticks": 0,  # the held swing is a blow emission, an outcome (tactical contract section 5)
    }
    return EntityUpdate(
        entity_id=entity.id,
        strategic=strat_up,
        navigation=NavigationUpdate(target_clear=True),
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=payload),
    )


def stalemate_break_update(entity: "EntityState", strat_up: Any, wander_to: Tuple[float, float], purpose: TargetPurpose, gated: bool) -> EntityUpdate:
    """The STALEMATE_BREAK wander to an already-chosen point. ``purpose`` is the caller's bound name; ``gated`` is True when ``wander_to`` came through the gate, False for the own-tile hold."""
    return EntityUpdate(
        entity_id=entity.id,
        strategic=strat_up,
        navigation=NavigationUpdate(target_set=wander_to, movement_mode_set=MovementMode.WANDER, target_purpose_set=purpose, target_gated_set=gated),
        task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": wander_to, "reason": "STALEMATE_BREAK"}),
    )


def leash_return_update(entity: "EntityState", tick: int) -> Optional[EntityUpdate]:
    """A mob beyond its leash that is not chasing, or past the chase limit, heads home (``LEASH_RETURN``); None otherwise (GAP-T08)."""
    is_engaged = foe_of(entity) is not None
    if not ((not is_engaged and LeashService.is_beyond_leash(entity)) or LeashService.should_give_up_chase(entity)):
        return None
    home_pos = LeashService.get_return_home_target(entity)
    purpose = purpose_of(entity, None, MovementMode.RETREAT)
    if not home_pos or propose_target(entity, home_pos, tick, purpose) is None:  # F2 class C: a suppressed home tile means the return does not fire
        return None
    return EntityUpdate(
        entity_id=entity.id,
        navigation=NavigationUpdate(target_set=home_pos, movement_mode_set=MovementMode.RETREAT, target_purpose_set=purpose, target_gated_set=True),
        task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": home_pos, "reason": "LEASH_RETURN"}),
    )

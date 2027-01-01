# Compliance IDs: COMB-368
"""An approach that does not close (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, divergence 2.270, mechanics ch04).

A pursuer released to the brain sees what it saw before and takes the same step, so two bodies that keep trading offsets never meet. What the brain may see in addition: its last closing
move did not bring it nearer (``TaskComponent.approach``) while the quarry is in motion and not carrying itself away. It then weighs pressing on against holding its ground to let the
quarry come: its own bravery sets the chance, a seeded draw per entity and tick settles it. No order between bodies and no geometry case."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Optional

from src.content.pursuit_settings import pursuit_settings
from src.core.approach_memory import ApproachMemory
from src.core.calendar import is_night
from src.core.enums import Domain
from src.core.movement_modes import MovementMode
from src.core.navigation_component import is_walking
from src.core.reflex_id import ReflexId, ReflexInput
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.appraisal import perceives
from src.engine.engagement_hold import closing_recent_ticks
from src.engine.legality import LegalityServiceV2
from src.engine.observed_acts import closed_the_distance
from src.engine.tactical_reflex import note_reflex
from src.engine.tile_distance import manhattan_tile_distance
from src.platform.rng import DeterministicRNG

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

PRESS_ON_DRAW_SALT = 2  # Domain.TACTICAL draws of one entity and tick: 0 and 1 are the wander destination's
REASON_AWAIT_QUARRY = "AWAIT_QUARRY"


def approach_now(state: "AuthoritativeState", entity: "EntityState", quarry: "EntityState", came_back: bool) -> ApproachMemory:
    """The memory of a closing move decided now (divergence 2.361). A new quarry, or a new smallest distance, counts from 0. A decision in reach, or nearer than at the
    last decision (it gains after the quarry had got away), leaves the count as it is. Any other counts 1, and more when the subject has stepped since its last decision onto a tile of its last four (``came_back``): it goes back and forth."""
    dist = manhattan_tile_distance(entity.navigation.position, quarry.navigation.position)
    here = (entity.navigation.position[0], entity.navigation.position[1])
    memory = entity.task.approach
    nearest, no_gain = dist, 0
    if memory is not None and memory.quarry_id == quarry.id and dist >= memory.nearest:
        nearest, no_gain = memory.nearest, memory.no_gain
        if dist >= memory.distance and not LegalityServiceV2.in_attack_reach(dist, LegalityServiceV2.effective_attack_range(entity, state)):
            no_gain += 1
            if came_back and here != memory.own_position:
                no_gain += pursuit_settings().stalemate_back_and_forth_weight
    return ApproachMemory(quarry_id=quarry.id, distance=dist, quarry_position=(quarry.navigation.position[0], quarry.navigation.position[1]),
                          own_position=here, nearest=nearest, no_gain=no_gain)


def remember_approach(update: EntityUpdate, memory: ApproachMemory) -> EntityUpdate:
    """``update`` (a move that closes on a quarry: pursuit, intercept or bracketing) with what the subject sees of the quarry now (``approach_now``)."""
    task = update.task
    if task is None:  # no move task staged: nothing for the memory to live on
        return update
    return replace(update, task=replace(task, approach_set=memory))


def with_haste(update: EntityUpdate, haste: float) -> EntityUpdate:
    """``update`` (a walk a decision sets) with how much that walk is worth. 0 states nothing: a new walk without haste means 0."""
    if haste <= 0.0 or update.navigation is None:
        return update
    return replace(update, navigation=replace(update.navigation, haste_set=haste))


def hasten_chase(entity: "EntityState", quarry: "EntityState", tick: int, strike_bid: float, update: EntityUpdate) -> EntityUpdate:
    """``update`` (a chase after a strike won: pursuit or intercept) with its haste: worth the strike's bid while the quarry moved lately and is not closing in, both as the danger reading sees them.
    The quarry's destination is not read."""
    fleeing = is_walking(quarry.navigation, tick, closing_recent_ticks()) and not closed_the_distance(quarry, entity, tick)
    return with_haste(update, strike_bid if fleeing else 0.0)


def press_on_chance(bravery: float) -> float:
    """The chance to press on when an approach does not close: the braver, the more likely (data: ``pursuit_settings``)."""
    settings = pursuit_settings()
    raw = settings.press_on_base + settings.press_on_bravery_weight * (bravery - 0.5)
    return min(settings.press_on_max, max(settings.press_on_min, raw))


def _quarry_comes_on(state: "AuthoritativeState", entity: "EntityState", quarry: "EntityState", memory: ApproachMemory) -> bool:
    """True when the subject perceives the quarry in motion (``is_walking`` over the window, or it stands elsewhere than remembered) and its motion did not carry it farther from
    where the subject stood when it last looked (the subject's own steps since then are not the quarry's flight)."""
    if not perceives(entity, quarry, night=is_night(state.world_time), tick=state.tick):
        return False
    there = quarry.navigation.position
    moving = is_walking(quarry.navigation, state.tick, pursuit_settings().quarry_motion_window_ticks) or (there[0], there[1]) != memory.quarry_position
    return moving and manhattan_tile_distance(memory.own_position, there) <= memory.distance


def await_quarry_update(state: "AuthoritativeState", entity: "EntityState", quarry: "EntityState", strat_up: Any) -> Optional[EntityUpdate]:
    """The held wait of a subject that lets its quarry come, or None when it goes on approaching."""
    memory = entity.task.approach
    if memory is None or memory.quarry_id != quarry.id:
        return None
    dist = manhattan_tile_distance(entity.navigation.position, quarry.navigation.position)
    if dist < memory.distance or LegalityServiceV2.in_attack_reach(dist, LegalityServiceV2.effective_attack_range(entity, state)):
        return None
    if not _quarry_comes_on(state, entity, quarry, memory):
        return None
    bravery = entity.identity.personality.bravery
    draw = DeterministicRNG(state.seed).get_float(Domain.TACTICAL, state.tick, entity.id, PRESS_ON_DRAW_SALT)
    if draw < press_on_chance(bravery):
        return None
    # A typed wait, the shape of WATCH_HOSTILE: it takes no step, ends with its action, and the memory goes with the move task, so the wait is one decision long.
    wait = EntityUpdate(
        entity_id=entity.id, strategic=strat_up,
        navigation=NavigationUpdate(movement_mode_set=MovementMode.HOLD, target_clear=True),
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "HOLD", "reason": REASON_AWAIT_QUARRY, "target_id": quarry.id}),
    )
    return note_reflex(state, entity, ReflexId.AWAIT_QUARRY, (ReflexInput("dist_to_quarry", dist, memory.distance, ">="), ReflexInput("bravery", bravery, None, None)), wait)

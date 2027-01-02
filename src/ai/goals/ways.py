"""
src/ai/goals/ways.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261009-A-STARVATION-DEATH-RECORDS-THE-WAYS-IN-REACH-AND-THE-WAYS-TRIED-M0-GATE-H6

The food ways (SURV-06) a subject can take now, as one pure read of the state. The hunger scorer and the starvation-death record both ask
this module, so what the pull judged open and what the record says were open cannot diverge. Nothing here changes state or behaviour.

`ways_in_reach` reads what the subject knows and perceives (M1 item 4). The starvation record's true column runs the same function on a copy of
the subject that knows every standing place.
"""
from __future__ import annotations

from dataclasses import replace
from enum import Enum
from typing import Optional, Tuple

from src.ai.goals.base import OpeningStepKind
from src.ai.goals.opening_steps import (
    closed_to_hunger,
    hunger_ranked_body,
    open_food_step_kinds,
    shop_sale_in_reach,
    work_in_reach,
)
from src.core.cognition import KnownPlace, known_place
from src.core.items import food_hunger_recovery
from src.core.navigation_purpose import OBJECTIVE_WALK_MODES
from src.core.state import AuthoritativeState, BuildingState, EntityState
from src.core.strategic import GoalKind
from src.engine.appraisal import can_eat_item
from src.engine.known_places import (
    every_standing_place,
    known_rest_place,
    with_known_places,
)
from src.engine.service_admission import admits
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.way_in_range import way_in_range
from src.engine.work_shift import inn_in_reach as _inn_in_reach
from src.strategy.destination_suppression import given_up


class WayKind(str, Enum):
    """The ways a hungry subject can come by a meal (SURV-06). A kind lists only the ways its diet allows."""
    CARRIED_FOOD = "CARRIED_FOOD"
    INN_MEAL = "INN_MEAL"
    FORAGE = "FORAGE"
    BUY = "BUY"                  # sell spare goods to a shop, then buy a meal
    WORK_SHIFT = "WORK_SHIFT"    # a paid shift at a building that can pay a wage
    SCAVENGE = "SCAVENGE"        # a carcass within reach holding food the diet can eat
    HUNT_EAT_RAW = "HUNT_EAT_RAW"  # a living creature the subject appraises as prey
    RECEIVE = "RECEIVE"            # declared; never returned until a social path exists


def inn_in_reach(entity: EntityState, state: AuthoritativeState) -> Optional[BuildingState]:
    """The nearest inn inside the subject's range that the body has not given up on for its hunger, or None (a range-bound subject's ways are inside its range, owner decision D57). One definition with the arrival's "a meal in reach": `work_shift.inn_in_reach`."""
    body = hunger_ranked_body(entity, state)
    return _inn_in_reach(state, entity, lambda p: not closed_to_hunger(body, state, (p.position[0], p.position[1])))


def known_bed(entity: EntityState, state: AuthoritativeState, goal: Optional[GoalKind] = None) -> Optional[KnownPlace]:
    """The one bed selection of the sleep and recover goals and the adventure recover route: the nearest place the subject remembers whose sign shows a rest (an inn or a home), open, not bed-refused, within bed reach and
    inside its home range, for a subject that would be served by its own state (the coin trait and the payment law). Whether a bed is free is found at the door, never read from afar.
    A body that lodges in a building has it as its bed, whatever coin it has left (one stay, one price).
    With a ``goal``, a bed the body has given up on for that goal is passed over for the next one."""
    own_bed_id = entity.navigation.lodged_in
    if own_bed_id is not None:
        own = known_place(entity, f"building:{own_bed_id}")
        if own is not None and "REST" in own.seen_state.serves:
            return own
    if not admits(entity, "REST"):
        return None
    x, y = entity.navigation.position
    return known_rest_place(state, entity, lambda p: abs(p.position[0] - x) + abs(p.position[1] - y) <= SLEEP_DEBT.bed_reach and way_in_range(entity, p.position)
                            and (goal is None or not given_up(entity, p.position, state.tick, goal, OBJECTIVE_WALK_MODES)))


def ways_in_reach(entity: EntityState, state: AuthoritativeState) -> Tuple[WayKind, ...]:
    """Every food way open to the subject now, in the fixed WayKind order. Pure: reads the state, writes nothing."""
    ways = []
    if any(food_hunger_recovery(stack.item_id) > 0.0 and can_eat_item(entity, stack.item_id) for stack in entity.inventory.items):
        ways.append(WayKind.CARRIED_FOOD)
    if inn_in_reach(entity, state) is not None and admits(entity, "EAT"):  # the one admission rule: diet (decision 44) and the payment law
        ways.append(WayKind.INN_MEAL)
    steps = open_food_step_kinds(entity, state)
    for step_kind, way in ((OpeningStepKind.FORAGE, WayKind.FORAGE), (OpeningStepKind.SCAVENGE, WayKind.SCAVENGE), (OpeningStepKind.HUNT, WayKind.HUNT_EAT_RAW)):
        if step_kind in steps:
            ways.append(way)
    if shop_sale_in_reach(entity, state) is not None:
        ways.append(WayKind.BUY)
    if work_in_reach(entity, state) is not None:
        ways.append(WayKind.WORK_SHIFT)
    return tuple(ways)


def true_ways_in_reach(entity: EntityState, state: AuthoritativeState) -> Tuple[WayKind, ...]:
    """Every food way that is truly open, by the same ``ways_in_reach`` run on a copy of the subject that knows every standing place, no
    refusal and no give-up (HUNT stays what it perceives). For the observer's record only: the copy is read and dropped, nothing is written and no RNG drawn."""
    places = every_standing_place(state, entity)
    spatial = replace(entity.cognition.memory.spatial, known_places={})
    memory = replace(entity.cognition.memory, spatial=spatial, navigation=replace(entity.cognition.memory.navigation, records=()))
    blank = replace(entity, cognition=replace(entity.cognition, memory=memory), navigation=replace(entity.navigation, giveup_records=()))
    return ways_in_reach(with_known_places(blank, places, len(places)), state)

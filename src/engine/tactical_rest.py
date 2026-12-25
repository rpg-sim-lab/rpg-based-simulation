"""
src/engine/tactical_rest.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261007-BIOLOGICAL-NEEDS-ESCALATE-ABOVE-ORDINARY-GOALS-BEFORE-THE-CONSEQUENCE-LINE-SURV-07

World Rule SURV-06: every kind with a rest need can rest in place, sleeping rough (the `REST` action, which recovers sleep debt
without a building), wherever it is not in danger; a bed (an inn or a home) only makes rest better, and rest never requires a
building. The dispatch carries the reason `REST_IN_PLACE` so a rest in place stays distinguishable from rest at the inn. World Rule SURV-07: a pressing need is acted on
in time. So an entity whose fatigue project would reach the inn only after its sleep debt has crossed
sleep's full line (`sleep_numbers().pull_full`, the collapse line), or whose fatigue project has no inn to walk to, rests where it stands, provided
no present threat to it holds (`read_threats`, AGENCY-07's predicate, is the "in danger" test).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Sequence, Tuple

from src.content.activity_settings import sleep_numbers
from src.core.items import food_hunger_recovery
from src.core.reflex_id import ReflexId, ReflexInput
from src.core.strategic import (
    GoalKind,
    ProjectStatus,
    gives_direction,
    is_rest_here,
)
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.appraisal import can_eat_item, refuses_body
from src.engine.biological_needs import need_rates
from src.engine.decision.threat_reading import read_threats
from src.engine.domain.core_actions import EAT_AT_CORPSE_REACH as CARCASS_NEAR
from src.engine.need_pull import SLEEP_LINE, arrival_fraction
from src.engine.service_reach import service_tile
from src.engine.sleep_debt import SLEEP_DEBT, is_rested_enough
from src.engine.starvation import STARVING_LINE
from src.engine.tactical_reflex import note_reflex
from src.engine.tactical_threat import need_yields

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

# The buildings whose service a REST uses (`town_resolution.SERVICE_KINDS["REST"]`): a bed.
BED_KINDS = frozenset({"inn", "home"})


def _fatigue_target(state: AuthoritativeState, entity: EntityState) -> Tuple[bool, Optional[Tuple[float, float]]]:
    """(has an active fatigue project that still gives direction, the position its objective walks to, or None when it names no place)."""
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    if project is None or project.status != ProjectStatus.ACTIVE or project.kind != GoalKind.FATIGUE:
        return False, None
    obj = next((o for o in project.objectives if o.id == strat.current_objective_id), None)
    if obj is None or is_rest_here(obj):
        return True, None  # rest where the body stands: its recorded position is not a place to walk to
    if not gives_direction(obj):
        return False, None  # not (True, None): that would start a REST where the body stands
    target_position = getattr(obj, "target_position", None)
    if target_position is not None:
        return True, (float(target_position[0]), float(target_position[1]))
    try:
        building = state.buildings.get(int(obj.target or ""))
    except (TypeError, ValueError):
        building = None
    if building is None:
        return True, None
    return True, (float(building.position[0]), float(building.position[1]))


def in_danger(entity: EntityState, hostiles: Sequence[EntityState], state: AuthoritativeState) -> bool:
    """The "in danger" test of the survival steps that happen in the open: a perceived hostile makes a present threat (`read_threats`, AGENCY-07: wounded, adjacent,
    targeted, closing, outmatched). Resting in place keeps these full terms, pressing or not (memo row 88, shape S1), and so does eating in place below the starving line
    (`meal_is_held_back`); the fatigue arrival under a pressing need reads the same predicate."""
    return read_threats(entity, list(hostiles), state).is_present  # tick: a hit the subject felt within the window makes its hitter a threat even when it stands still


def meal_is_held_back(entity: EntityState, hostiles: Sequence[EntityState], state: AuthoritativeState) -> bool:
    """True when a hostile holds the subject off food it can eat where it stands (carried, or a carcass beside it). At or past `STARVING_LINE` only a hostile
    ACTING on the subject does (`need_yields`): health is already going, so one merely in view costs the subject more by waiting than by eating. Below the line,
    or with no tick to judge an act by, the full `in_danger` terms hold."""
    if state.tick is not None and entity.biological.hunger >= STARVING_LINE:
        return need_yields(entity, hostiles, state.tick)
    return in_danger(entity, hostiles, state)


def rest_in_place_update(
    state: AuthoritativeState, entity: EntityState, hostiles: Sequence[EntityState]
) -> Optional[EntityUpdate]:
    """A rest-where-you-stand update for a fatigue project that cannot reach a bed in time, or None to decide as usual."""
    if entity.navigation.lodged_in is not None:  # it already lies in a bed: a fresh in-place rest would replace the rest that bed was granted for
        return None
    has_project, target = _fatigue_target(state, entity)
    if not has_project or is_rested_enough(entity.biological.sleep_debt):  # a sleep already chosen rests to the end
        return None
    if in_danger(entity, hostiles, state):
        return None  # in danger (a perceived hostile makes a present threat); a wound alone, with no hostile in view, is not
    if target is not None:
        px, py = entity.navigation.position
        if service_tile(state, (int(px), int(py)), BED_KINDS) is not None:
            return None  # within reach of a bed: the building branch dispatches the rest
        travel = abs(px - target[0]) + abs(py - target[1])
        if arrival_fraction(entity.biological.sleep_debt, need_rates(entity)[1], travel, SLEEP_LINE) < sleep_numbers().pull_full:
            return None  # the bed is reachable in time: keep walking to it
    return EntityUpdate(
        entity_id=entity.id,
        navigation=NavigationUpdate(target_clear=True),
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "REST", "reason": "REST_IN_PLACE"}),
    )


# Hunger at or above which a subject carrying food eats it (SURV-06: carried food is a way to eat that needs no building).
# One meal removes a food item's `hunger_recovery`, so below this a carried meal would be wasted.
EAT_CARRIED_MIN_HUNGER = 40.0


def eat_carried_update(entity: EntityState, hostiles: Sequence[EntityState], state: AuthoritativeState) -> Optional[EntityUpdate]:
    """An eat-what-you-carry update for a hungry subject holding food, or None. No building is needed; `meal_is_held_back` says when a hostile outranks it."""
    if entity.biological.hunger < EAT_CARRIED_MIN_HUNGER:
        return None
    if not any(food_hunger_recovery(stack.item_id) > 0.0 and stack.quantity > 0 and can_eat_item(entity, stack.item_id)
               for stack in entity.inventory.items):
        return None
    if meal_is_held_back(entity, hostiles, state):
        return None
    return EntityUpdate(
        entity_id=entity.id,
        navigation=NavigationUpdate(target_clear=True),
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT", "reason": "EAT_CARRIED"}),
    )


def eat_at_corpse_in_place_update(
    state: AuthoritativeState, entity: EntityState, hostiles: Sequence[EntityState]
) -> Optional[EntityUpdate]:
    """Decision 44: a hungry subject at, or just beside, a carcass whose food its diet allows eats it where it lies (within a stride of it), at
    the same hunger a carried meal would be eaten (one gate for the hunt and the meal). This is what makes a kill
    lead to the meal: the killer is beside its own fresh kill. A kind never eats a carcass of its own species; `meal_is_held_back` says when a hostile outranks it."""
    if entity.biological.hunger < EAT_CARRIED_MIN_HUNGER or not state.corpses:
        return None
    if meal_is_held_back(entity, hostiles, state):
        return None
    px, py = entity.navigation.position
    best, best_distance = None, 0.0
    for corpse_id in sorted(state.corpses):
        corpse = state.corpses[corpse_id]
        distance = abs(px - corpse.position[0]) + abs(py - corpse.position[1])
        if distance > CARCASS_NEAR or not any(i.quantity > 0 and can_eat_item(entity, i.item_id) for i in corpse.items):
            continue
        dead = state.entities.get(corpse.original_entity_id)
        if dead is not None and refuses_body(entity, dead):
            continue
        if best is None or distance < best_distance:
            best, best_distance = corpse, distance
    if best is None:
        return None
    return EntityUpdate(
        entity_id=entity.id,
        navigation=NavigationUpdate(target_clear=True),
        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": best.id}),
    )


def in_place_survival_update(
    state: AuthoritativeState, entity: EntityState, hostiles: Sequence[EntityState]
) -> Optional[EntityUpdate]:
    """A survival action that needs no building: rest in place, else eat carried food; None to decide as usual."""
    if (rest := rest_in_place_update(state, entity, hostiles)) is not None:
        return note_reflex(state, entity, ReflexId.REST_IN_PLACE, (ReflexInput("sleep_debt", entity.biological.sleep_debt, SLEEP_DEBT.wake_line, ">="),), rest)
    if (carried := eat_carried_update(entity, hostiles, state)) is not None:
        return note_reflex(state, entity, ReflexId.EAT_CARRIED, (ReflexInput("hunger", entity.biological.hunger, EAT_CARRIED_MIN_HUNGER, ">="),), carried)
    if (corpse := eat_at_corpse_in_place_update(state, entity, hostiles)) is not None:
        return note_reflex(state, entity, ReflexId.EAT_AT_CORPSE, (ReflexInput("hunger", entity.biological.hunger, EAT_CARRIED_MIN_HUNGER, ">="),), corpse)
    return None

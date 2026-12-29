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

from typing import TYPE_CHECKING, Any, Dict, Optional, Sequence, Tuple

from src.content.activity_settings import sleep_numbers
from src.content.decision_settings import decision_settings
from src.core.held_intent import IntentSubject, SubjectKind
from src.core.items import food_hunger_recovery
from src.core.lodging_rules import REST_AWAKE, is_resting_awake
from src.core.strategic import (
    REST_SPOT_TARGET_ID,
    GoalKind,
    ObjectiveState,
    ProjectState,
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
from src.engine.rest_tile import may_rest_at
from src.engine.service_reach import service_tile
from src.engine.sleep_debt import is_asleep, is_rested_enough
from src.engine.walking_clock import own_pace
from src.engine.wear import wear_choice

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
    targeted, closing, outmatched). Resting in place keeps these full terms, pressing or not (memo row 88, shape S1); the fatigue arrival under a pressing need reads the same predicate."""
    return read_threats(entity, list(hostiles), state).is_present  # tick: a hit the subject felt within the window makes its hitter a threat even when it stands still


def rest_in_place_update(
    state: AuthoritativeState, entity: EntityState, hostiles: Sequence[EntityState]
) -> Optional[EntityUpdate]:
    """A rest-where-you-stand update for a fatigue project that cannot reach a bed (or the tile it walks to, to rest on) in time, or None to decide as usual. A rest is started only where
    `may_rest_at` allows one (never refused, never a door tile; divergence 2.319); a sleep already held goes on where it is."""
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
        travel = (abs(px - target[0]) + abs(py - target[1])) * own_pace(entity)  # ticks
        if arrival_fraction(entity.biological.sleep_debt, need_rates(entity)[1], travel, SLEEP_LINE) < sleep_numbers().pull_full:
            return None  # the bed is reachable in time: keep walking to it
    if not _tile_allows_rest(state, entity):
        return None  # no rest may start on this tile: go on, and the next decision names another
    return _act_here_update(entity, {"action": "REST", "reason": "REST_IN_PLACE"})


def recover_rest_update(
    state: AuthoritativeState, entity: EntityState, project: ProjectState, obj: ObjectiveState, hostiles: Sequence[EntityState]
) -> Optional[EntityUpdate]:
    """The awake rest (``REST_AWAKE``) of a recover project with no bed, once the body is on the tile it rests on, or None to decide as usual (a body already holding it keeps its task)."""
    if project.kind != GoalKind.RECOVER or project.status != ProjectStatus.ACTIVE or not _on_its_resting_tile(entity, obj):
        return None
    if entity.navigation.lodged_in is not None or is_resting_awake(entity.task):
        return None
    if in_danger(entity, hostiles, state) or not _tile_allows_rest(state, entity):
        return None
    return _act_here_update(entity, {"action": REST_AWAKE, "reason": "RECOVER_IN_PLACE"})


def _on_its_resting_tile(entity: EntityState, obj: ObjectiveState) -> bool:
    if is_rest_here(obj):
        return True
    return obj.target == REST_SPOT_TARGET_ID and obj.target_position is not None and tuple(entity.navigation.position) == tuple(obj.target_position)


def _tile_allows_rest(state: AuthoritativeState, entity: EntityState) -> bool:
    """A sleep already held goes on where it is; otherwise the tile must allow a rest to start (`may_rest_at`)."""
    return is_asleep(entity) or may_rest_at(state, entity, (int(entity.navigation.position[0]), int(entity.navigation.position[1])))


Meal = Tuple[IntentSubject, EntityUpdate]


def food_at_hand(state: AuthoritativeState, entity: EntityState) -> Optional[Meal]:
    """The meal a hungry subject can eat where it stands, as (what it eats, the eat update), or None: food it carries (SURV-06: no building is needed),
    else a carcass at or just beside it (decision 44, so a kill leads to the meal). Offered from ``at_hand_food_line`` hunger (data); a kind never eats a
    carcass of its own species. Whether a threat outranks the meal is the scored brain's comparison, not asked here."""
    if entity.biological.hunger < decision_settings().at_hand_food_line:
        return None
    carried = tuple(sorted({stack.item_id for stack in entity.inventory.items
                            if stack.quantity > 0 and food_hunger_recovery(stack.item_id) > 0.0 and can_eat_item(entity, stack.item_id)}))
    if carried:
        return IntentSubject(SubjectKind.ITEM, carried), _act_here_update(entity, {"action": "EAT", "reason": "EAT_CARRIED"})
    if (corpse_id := _carcass_beside(state, entity)) is None:
        return None
    return IntentSubject(SubjectKind.CORPSE, (corpse_id,)), _act_here_update(entity, {"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": corpse_id})


def gear_at_hand(entity: EntityState) -> Optional[EntityUpdate]:
    """The EQUIP task of a body that carries something better than what it wears, or None. No goal bids on it: it costs one turn where the body stands."""
    if wear_choice(entity) is None:
        return None
    return _act_here_update(entity, {"action": "EQUIP", "reason": "EQUIP_CARRIED"})


def _act_here_update(entity: EntityState, payload: Dict[str, Any]) -> EntityUpdate:
    return EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(target_clear=True),
                        task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=payload))


def _carcass_beside(state: AuthoritativeState, entity: EntityState) -> Optional[int]:
    px, py = entity.navigation.position
    best, best_distance = None, 0.0
    for corpse_id in sorted(state.corpses or {}):
        corpse = state.corpses[corpse_id]
        distance = abs(px - corpse.position[0]) + abs(py - corpse.position[1])
        if distance > CARCASS_NEAR or not any(i.quantity > 0 and can_eat_item(entity, i.item_id) for i in corpse.items):
            continue
        dead = state.entities.get(corpse.original_entity_id)
        if dead is not None and refuses_body(entity, dead):
            continue
        if best is None or distance < best_distance:
            best, best_distance = corpse, distance
    return None if best is None else best.id

"""
src/engine/tactical_objective.py
───────────────────────────────────────────────────────────────────────────────
The objective-pursuit step of the tactical pass (Pillar 5.1): walk to, or act at, the subject's current objective.

Moved out of `TacticalDecisionSystem.evaluate_entity_intent` (it sat inside the `if not hostiles:` block) unchanged in behaviour, so the pressing-need path
(SURV-07 LAW P, TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED) can run it with hostiles in sight and the no-hostile path runs it as before.
`resolve` is `TacticalDecisionSystem._resolve_target_position` (passed in: this module does not import the tactical system).
"""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Callable, List, Optional, Sequence, Tuple

from src.core.arrival import has_arrived
from src.core.calendar import is_night
from src.core.enums import ReasonCode
from src.core.held_intent import IntentSubject, SubjectKind
from src.core.lodging_rules import REST_AWAKE, SLEEP_ACTIONS, is_lodged
from src.core.navigation_purpose import (
    NO_PROJECT_KIND,
    OBJECTIVE_WALK_MODE,
    TargetPurpose,
    purpose_of,
    stored_purpose,
    walk_is_orphaned,
)
from src.core.strategic import (
    LEAVE_SPOT_TARGET_ID,
    REST_SPOT_TARGET_ID,
    SEARCH_TARGET_ID,
    SEEK_WORK_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveStatus,
    ProjectEnd,
    ProjectStatus,
    end_record,
    gives_direction,
    is_rest_here,
    same_kind,
)
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    StrategicUpdate,
    TaskUpdate,
)
from src.domains.adventure.resolver import ObjectiveIntentResolver
from src.engine.appraisal import perceives
from src.engine.building_arrival import building_arrival_update
from src.engine.danger_reports import release_held_task
from src.engine.domain.core_actions import interact_target_unavailable
from src.engine.errand_ways import way_of
from src.engine.intent.action_intent import ActionIntentAdapter
from src.engine.interruption import woke_last_tick
from src.engine.lodging import rest_would_lodge, uses_a_bed
from src.engine.rest_tile import on_a_door, tile_off_the_doors
from src.engine.sleep_debt import is_asleep
from src.engine.tactical_avoid import eat_at_hunger_corpse
from src.engine.tactical_rest import Meal, in_danger, recover_rest_update
from src.engine.tile_offer import first_takeable
from src.strategy.destination_suppression import (
    ObjectiveDestinationSuppressed,
    propose_target,
)

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ObjectiveState, ProjectState

Resolver = Callable[["AuthoritativeState", "ObjectiveState"], Tuple[Optional[Tuple[float, float]], Optional[int], Optional[int]]]


def _walk_to(entity: "EntityState", target_pos: Tuple[float, float], purpose: TargetPurpose) -> EntityUpdate:
    """Still en route: set the nav target (stored with ``purpose``, the caller's bound name, as gated) and stay idle so the brain re-evaluates on each cadence tick."""
    return EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(target_set=target_pos, movement_mode_set=OBJECTIVE_WALK_MODE, target_purpose_set=purpose, target_gated_set=True))


def _stands_in_a_door(state: "AuthoritativeState", entity: "EntityState") -> bool:
    """True for a body up and about on a door tile: one that sleeps or lodges there is left where it is."""
    here = entity.navigation.position
    return on_a_door(state, (int(here[0]), int(here[1]))) and not is_asleep(entity) and not is_lodged(entity)


def walk_off_the_door(state: "AuthoritativeState", entity: "EntityState") -> Optional[EntityUpdate]:
    """The walk from the door tile ``entity`` stands on to a free tile beside it, or None: it stands in no door, or no tile is free."""
    if not _stands_in_a_door(state, entity):
        return None
    purpose = purpose_of(entity, None, OBJECTIVE_WALK_MODE)
    tile = tile_off_the_doors(state, entity, purpose)
    target = None if tile is None else propose_target(entity, tile, state.tick, purpose)
    return None if target is None else _walk_to(entity, target, purpose)


def step_aside_update(state: "AuthoritativeState", entity: "EntityState", ends_task: bool) -> Optional[EntityUpdate]:
    """What a body that decided to idle does about the door tile it stands on: the walk off it, or an empty update when there is no tile to walk to. None when there is nothing to say: it is not on a
    door tile, it sleeps or lodges, it holds an act (``ends_task``: the held task is one this decision ends, so it is none) or it walks elsewhere for a project it still holds."""
    here = entity.navigation.position
    if not _stands_in_a_door(state, entity):
        return None
    if not ends_task and (entity.action is not None or (entity.task.work_kind == "ENTITY_ACT" and entity.task.payload)):
        return None
    walk, walked_for = entity.navigation.target, stored_purpose(entity)
    if walk is not None and walk != here and walked_for is not None and walked_for.project_kind != NO_PROJECT_KIND and not walk_is_orphaned(entity):
        return None
    aside = walk_off_the_door(state, entity)
    return EntityUpdate(entity_id=entity.id) if aside is None else aside


def _fatigue_arrival_waits(state: "AuthoritativeState", entity: "EntityState", obj: "ObjectiveState", resolve: Resolver, hostiles: Sequence["EntityState"]) -> bool:
    """With hostiles in sight, a fatigue arrival (the subject is within a step of the building) dispatches its REST only if the REST lodges (a bed is delivered) or the AGENCY-07 terms
    are clear; otherwise it waits (nothing is dispatched and the project stays current), because a rest on the reach tile beside a hostile is the widening memo row 88 leaves to the
    owner (SURV-06). Walking to the building is not an arrival and is never held here."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if not hostiles or project is None or str(getattr(project.kind, "value", project.kind)).lower() != "fatigue":
        return False
    target_pos, _, building_id = resolve(state, obj)
    if not target_pos or building_id is None or not has_arrived(entity.navigation.position, target_pos):
        return False
    return not rest_would_lodge(state, entity, state.buildings.get(building_id)) and in_danger(entity, hostiles, state)


def _place_is_gone(state: "AuthoritativeState", entity: "EntityState", obj: "ObjectiveState") -> bool:
    """For an arrived objective that resolved to no node and no building: True when its target is a place id (a number naming no entity target) with nothing of that id standing, a carcass included. A living counterparty of the subject's contract is a body, not a place."""
    if obj.target_entity_id is not None or obj.target is None:
        return False
    try:
        place = int(obj.target)
    except ValueError:
        return False
    partner = state.entities.get(place)
    if partner is not None and partner.combat.alive and any(c.source_id == place for c in entity.strategic.contracts.values()):
        return False
    return place not in state.corpses


def _way_closed(entity: "EntityState", project: "ProjectState", tick: int) -> EntityUpdate:
    """Arrived, and there is nothing to do here for this body: the project ends with the typed way-closed end."""
    return EntityUpdate(entity_id=entity.id, strategic=StrategicUpdate(projects_add_or_update=[end_record(project, ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED, tick)],
                                                                       current_project_id_set="", current_objective_id_set=""))


def _cannot_gather(state: "AuthoritativeState", entity: "EntityState", node_id: int) -> bool:
    return interact_target_unavailable(state, entity, node_id) is ReasonCode.CANNOT_GATHER


def _errand_door_step(entity: "EntityState", payload: Optional[dict]) -> EntityUpdate:
    """The act of an errand's way at its place. With nothing to do there the body idles, and the strategic pass ends the errand."""
    return EntityUpdate(entity_id=entity.id) if payload is None else EntityUpdate(entity_id=entity.id, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=payload))


def _node_step(state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", node_id: int) -> EntityUpdate:
    """At a resource node: gather it, or end the project when it cannot be gathered."""
    return _way_closed(entity, project, state.tick) if _cannot_gather(state, entity, node_id) else _hold_taking(entity, node_id)


def _reach_location_step(state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", obj: "ObjectiveState", resolve: Resolver) -> Optional[EntityUpdate]:
    target_pos, node_id, building_id = resolve(state, obj)
    if is_rest_here(obj):
        target_pos = entity.navigation.position  # arrived where it stands: the recorded tile is never walked back to
    if not target_pos:
        return None
    step = _walk_or_use(state, entity, project, obj, target_pos)
    if step is not None:
        return step
    if node_id is not None:
        return _node_step(state, entity, project, node_id)
    if building_id is not None:
        return building_arrival_update(state, entity, project, building_id)
    seeking_work = obj.target == SEEK_WORK_TARGET_ID and str(getattr(project.kind, "value", project.kind)).lower() == "hunger"
    # Arrived at a carcass the hunger goal pointed at (decision 44): eat where it lies. Else ask for the first thing lying here that the body can take.
    meal = eat_at_hunger_corpse(entity, state, project, obj)
    if meal is not None:
        return meal
    offered = first_takeable(state, entity, target_pos)
    if offered is not None:
        return _hold_taking(entity, offered)
    if seeking_work or _place_is_gone(state, entity, obj):
        # Arrived, and the way is closed: at the SEEK_WORK target, the town centre (decision 73, divergence 2.218: the next tick re-decides, so `earn_then_buy` can open here), or at the remembered
        # spot of a place that no longer stands. The project ends with the typed way-closed end, as a fatigue project that finds no bed does (`building_arrival`).
        return _way_closed(entity, project, state.tick)
    return EntityUpdate(entity_id=entity.id)


def _closed_node_end(state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", obj: "ObjectiveState", resolve: Resolver) -> Optional[EntityUpdate]:
    """The way-closed end when the body has arrived, to harvest it, at a node it may not gather; None otherwise."""
    if obj.kind != ObjectiveKind.REACH_RESOURCE or not obj.target:
        return None
    target_pos, node_id, _ = resolve(state, obj)
    if node_id is None or not target_pos or not has_arrived(entity.navigation.position, target_pos) or not _cannot_gather(state, entity, node_id):
        return None
    return _way_closed(entity, project, state.tick)


_STOOD_ON_TARGET_IDS = frozenset({REST_SPOT_TARGET_ID, LEAVE_SPOT_TARGET_ID})


def _walk_or_use(state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", obj: "ObjectiveState", target_pos: tuple[float, float]) -> Optional[EntityUpdate]:
    """The walk to the target, or a way's act there; None for a body arrived with no way. A ``from_reach`` way acts without walking once its task is there."""
    way = way_of(project.kind, obj.errand_act)
    reached = None if way is None or not way.from_reach else way.door_task(state, entity, project, obj)
    short_of_spot = obj.target in _STOOD_ON_TARGET_IDS and tuple(entity.navigation.position) != tuple(target_pos)  # the tile itself is stood on: one tile beside it may be a door, or land that harms
    if reached is None and (short_of_spot or not has_arrived(entity.navigation.position, target_pos)):
        purpose = purpose_of(entity, None, OBJECTIVE_WALK_MODE)
        if propose_target(entity, target_pos, state.tick, purpose) is None:
            return ObjectiveDestinationSuppressed(entity_id=entity.id)
        return _walk_to(entity, target_pos, purpose)
    if way is None:
        return None
    return _errand_door_step(entity, reached if way.from_reach else way.door_task(state, entity, project, obj))


def _hold_taking(entity: "EntityState", target_id: int) -> EntityUpdate:
    """Arrived at a resource node or a thing to take: ask for it. The action step starts it, ends it and gives the goods."""
    return EntityUpdate(entity_id=entity.id, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "INTERACT", "target_id": target_id}))


def _other_objective_step(state: "AuthoritativeState", entity: "EntityState", obj: "ObjectiveState", neighbors: Optional[List["EntityState"]], resolve: Resolver) -> EntityUpdate:
    """Every other ObjectiveKind System A/B can produce reaches real execution via ObjectiveIntentResolver + ActionIntentAdapter, not just REACH_LOCATION."""
    target_pos, node_id = None, None
    if obj.target:
        target_pos, node_id, _ = resolve(state, obj)
    if target_pos:
        if not has_arrived(entity.navigation.position, target_pos):
            purpose = purpose_of(entity, None, OBJECTIVE_WALK_MODE)
            if propose_target(entity, target_pos, state.tick, purpose) is None:
                return ObjectiveDestinationSuppressed(entity_id=entity.id)
            return _walk_to(entity, target_pos, purpose)
        if obj.kind == ObjectiveKind.REACH_RESOURCE and node_id is not None:
            return _hold_taking(entity, node_id)
    intent = ObjectiveIntentResolver.resolve(entity.id, obj, payload={"position": target_pos} if target_pos else {})
    updates = ActionIntentAdapter.execute(entity, intent, current_tick=state.tick, neighbor_view=neighbors, context=state)
    return updates.get(entity.id, EntityUpdate(entity_id=entity.id))


def _held_target_unperceived(state: "AuthoritativeState", entity: "EntityState", obj: "ObjectiveState") -> bool:
    """True when the objective names a body (typed ``target_entity_id``) the subject does not perceive now (PERC-02: a decision acts on another body only if it perceives it).
    The step then reads no position of that body; the subject's navigation target (the tile it was last walking to, set while the body was perceived) stands until the
    strategic pass ends the objective (``entity_target_outcome``). A body lying in reach counts as perceived (the same gate; only the alive requirement is skipped)."""
    if obj.target_entity_id is None:
        return False
    target = state.entities.get(obj.target_entity_id)
    return target is not None and not perceives(entity, target, night=is_night(state.world_time), tick=state.tick, include_dead=True)


def _continue_lodged_rest(state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", obj: "ObjectiveState") -> Optional[EntityUpdate]:
    """A body lodged for this fatigue or recover project keeps its rest: its reach objective RESOLVED when the bed was granted (`lodging.resolve_arrival`), the rest it arrived for did not.
    Continuing a rest where the body lies is not a direction, so nothing outside the building it lodges in is dispatched. None for every other subject."""
    inn = entity.navigation.lodged_in
    if inn is None or obj.status != ObjectiveStatus.RESOLVED or not uses_a_bed(project):
        return None
    return building_arrival_update(state, entity, project, inn)


def _end_held_sleep(entity: "EntityState", tick: int, obj: "ObjectiveState", update: Optional[EntityUpdate]) -> Optional[EntityUpdate]:
    """A step that walks ends a held SLEEP or REST, or the sleep stands and the body stays: a sleeper does not walk.
    Any walk off its own tile counts, one tile included (`has_arrived` would let a sleeper step to the next tile).
    It ends in the same update for a walk to a known way, so the body goes (and a lodger leaves its bed): only on the tick after a wake,
    when the pass has chosen the goal the step belongs to. A SEARCH has no known food at its end, so the body sleeps on where it lies and
    searches once rested. A walk names only a destination, so without the end the held task stands, the body counts as resting and a
    lodger's destination is stripped (`lodging.suppress_stayer_movement`).
    A held awake rest (``REST_AWAKE``) is ended by any such step at once: its body did not sleep, so there is no wake tick to wait for and it walks to a SEARCH too."""
    if update is None or update.task is not None or update.navigation is None or update.navigation.target_set is None:
        return update
    action = entity.task.payload.get("action")
    if (action not in SLEEP_ACTIONS and action != REST_AWAKE) or update.navigation.target_set == entity.navigation.position:
        return update
    if action == REST_AWAKE:
        return replace(update, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}))
    if obj.target == SEARCH_TARGET_ID:
        return EntityUpdate(entity_id=entity.id)
    if not woke_last_tick(entity, tick):
        return EntityUpdate(entity_id=entity.id)
    return replace(update, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}))


def _walk_and_end_held_rest(state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", obj: "ObjectiveState", resolve: Resolver) -> Optional[EntityUpdate]:
    """The walk (or arrival) of a reach-location objective, releasing the held task it replaces and ending a held sleep or rest that the walk takes the body out of."""
    return _end_held_sleep(entity, state.tick, obj, release_held_task(entity, project, obj, _reach_location_step(state, entity, project, obj, resolve)))


def _current_project_and_objective(entity: "EntityState") -> Tuple[Optional["ProjectState"], Optional["ObjectiveState"]]:
    """The body's current project and the objective it names, each None when it is missing."""
    strat = entity.strategic
    project = strat.projects.get(strat.current_project_id or "")
    if project is None or not strat.current_objective_id:
        return project, None
    return project, next((o for o in project.objectives if o.id == strat.current_objective_id), None)


def pursue_objective(state: "AuthoritativeState", entity: "EntityState", neighbors: Optional[List["EntityState"]], resolve: Resolver,
                     hostiles: Sequence["EntityState"] = ()) -> Optional[EntityUpdate]:
    """The step toward the current objective, or None when the objective gives no step (a finished one gives none, `gives_direction`; DEFEAT_ENEMY is the hostile-engagement branch's). `hostiles` are the attack targets in
    sight, read by the fatigue arrival."""
    project, obj = _current_project_and_objective(entity)
    if project is None or obj is None:
        return None
    if not gives_direction(obj):
        return _continue_lodged_rest(state, entity, project, obj)
    if obj.kind == "reach_location":
        if not obj.target or _held_target_unperceived(state, entity, obj):
            return None
        if _fatigue_arrival_waits(state, entity, obj, resolve, hostiles):
            return EntityUpdate(entity_id=entity.id)
        return recover_rest_update(state, entity, project, obj, hostiles) or _walk_and_end_held_rest(state, entity, project, obj, resolve)
    if obj.kind not in (ObjectiveKind.REACH_LOCATION, ObjectiveKind.DEFEAT_ENEMY):
        step = _closed_node_end(state, entity, project, obj, resolve) or _other_objective_step(state, entity, obj, neighbors, resolve)
        return _end_held_sleep(entity, state.tick, obj, step)
    return None


def _meal_at_corpse(
    state: "AuthoritativeState", entity: "EntityState", project: "ProjectState", obj: "ObjectiveState"
) -> Optional["Meal"]:
    """The arrived meal when the objective names a carcass rather than a building."""
    update = eat_at_hunger_corpse(entity, state, project, obj)
    if update is None or update.task is None or update.task.payload_set is None:
        return None
    return IntentSubject(SubjectKind.CORPSE, (update.task.payload_set["corpse_id"],)), update


def arrived_meal(state: "AuthoritativeState", entity: "EntityState", resolve: Resolver) -> Optional[Meal]:
    """The meal the subject's hunger project has arrived at, as (what it eats, the eat update), or None: the served meal of the building in reach, or
    the carcass its objective names. No line of its own: the comparison's floor is the only one."""
    project, obj = _current_project_and_objective(entity)
    if project is None or project.status != ProjectStatus.ACTIVE or not same_kind(project, GoalKind.HUNGER):
        return None
    if obj is None or not gives_direction(obj) or obj.kind != "reach_location" or not obj.target or _held_target_unperceived(state, entity, obj):
        return None
    target_pos, node_id, building_id = resolve(state, obj)
    if not target_pos or node_id is not None or not has_arrived(entity.navigation.position, target_pos):
        return None
    if building_id is None:
        return _meal_at_corpse(state, entity, project, obj)
    step = building_arrival_update(state, entity, project, building_id)
    if step is None or step.task is None or (step.task.payload_set or {}).get("action") != "EAT":
        return None
    return IntentSubject(SubjectKind.PLACE, (building_id,)), release_held_task(entity, project, obj, step) or step

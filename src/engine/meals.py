"""The one meal question: whether food can be eaten, what the meal takes and what it gives, from the bag, at a corpse or at an inn.

Every place that would work that out for itself asks here. Who the inn's services are open to (coin, diet, purse) is `service_admission`, the same rule for the meal and the bed.
A visit to an inn is one meal: the inn's meal carries the end of the hunger project that stands at that inn, so coin, food and the end of the visit land together or not at all.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Iterable, List, Optional, Tuple

from src.content.service_rows import inn_meal
from src.core.action_record import ActionTarget, TargetSort
from src.core.enums import ReasonCode
from src.core.inventory import remove_stacks
from src.core.items import food_hunger_recovery
from src.core.models.inventory import ItemStack
from src.core.strategic import (
    GoalKind,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
    same_kind,
)
from src.core.updates import BiologicalUpdate, ResourceTransferIntent, StrategicUpdate
from src.engine.appraisal import (
    can_eat_item,
    can_use_inn_meal,
    refuses_body,
    refuses_body_kind,
    species_of,
)
from src.engine.serves import keeps_coin
from src.engine.service_admission import refusal_reason, service_terms

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

#: How close (Manhattan tiles) an eater must be to a carcass to eat from it: within a stride of where its kill fell (a body is displaced a tile
#: or two as it falls and the killer holds still), a little farther than the reach for looting one.
EAT_AT_CORPSE_REACH = 2.0


def edible_stacks(eater: "EntityState", stacks: Iterable[Any]) -> List[Any]:
    """The stacks of ``stacks`` that hold food the eater's diet can eat, in their order."""
    return [s for s in stacks if getattr(s, "quantity", 1) > 0 and food_hunger_recovery(s.item_id) > 0.0 and can_eat_item(eater, s.item_id)]


def carries_food(entity: "EntityState") -> bool:
    """True when the body carries food it can eat. It eats that once hungry enough, so earning is then no way to food. Read by the sale half, the shift half, the earn step, the SEARCH blocker, a waiting
    body's choice of another place and the scheduler's wake, so they cannot disagree."""
    return bool(edible_stacks(entity, entity.inventory.items))


def _unit_of(eater: "EntityState", stacks: Iterable[Any], source_id: int, source_kind: str, tick: int) -> List[ResourceTransferIntent]:
    """One transfer that uses up a unit of the first edible stack and applies its hunger recovery, or none when none is edible."""
    found = edible_stacks(eater, stacks)
    if not found:
        return []
    item_id = found[0].item_id
    return [ResourceTransferIntent(
        source_id=source_id, source_kind=source_kind, transfer_kind="EAT", is_group_required=False,
        items_remove=[ItemStack(item_id=item_id, quantity=1)],
        biological_upd=BiologicalUpdate(hunger_delta=-food_hunger_recovery(item_id), last_meal_tick_set=tick))]


def carried_meal(entity: "EntityState", current_tick: int) -> List[ResourceTransferIntent]:
    """The meal of the first carried food item, or none when nothing edible is carried."""
    return _unit_of(entity, entity.inventory.items, entity.id, "CARRIED_FOOD", current_tick)


def corpse_meal(entity: "EntityState", corpse: Any, current_tick: int, dead: Optional["EntityState"] = None) -> List[ResourceTransferIntent]:
    """A unit of food eaten from ``corpse`` where it lies (decision 44), or none when the eater is out of reach, a kind taboo forbids the ``dead`` body or the carcass holds nothing its diet can eat.
    The corpse id is the transfer's source id: the meal is traceable to that body."""
    if corpse is None or (dead is not None and refuses_body_kind(entity, species_of(dead) or None)):
        return []
    px, py = entity.navigation.position
    if abs(px - corpse.position[0]) + abs(py - corpse.position[1]) > EAT_AT_CORPSE_REACH:
        return []
    return _unit_of(entity, corpse.items, corpse.id, "CORPSE_FOOD", current_tick)


def corpse_beside(state: "AuthoritativeState", entity: "EntityState") -> Optional[int]:
    """The nearest carcass in reach that holds food the body can eat and will eat, or None."""
    px, py = entity.navigation.position
    best, best_distance = None, 0.0
    for corpse_id in sorted(state.corpses or {}):
        corpse = state.corpses[corpse_id]
        distance = abs(px - corpse.position[0]) + abs(py - corpse.position[1])
        if distance > EAT_AT_CORPSE_REACH or not edible_stacks(entity, corpse.items):
            continue
        dead = state.entities.get(corpse.original_entity_id)
        if dead is not None and refuses_body(entity, dead):
            continue
        if best is None or distance < best_distance:
            best, best_distance = corpse, distance
    return None if best is None else best.id


def completed_project(project: ProjectState) -> StrategicUpdate:
    """The update that completes ``project`` (its active objective resolved) and clears the subject's current project."""
    objectives = [replace(o, status=ObjectiveStatus.RESOLVED) if o.id == project.active_objective_id else o for o in project.objectives]
    return StrategicUpdate(projects_add_or_update=[replace(project, objectives=objectives, status=ProjectStatus.COMPLETED)],
                           current_project_id_set="", current_objective_id_set="")


def _visit_end(entity: "EntityState", building_id: int) -> Optional[StrategicUpdate]:
    """The end of the visit: the completion of the body's current hunger project when it stands at this building, else None."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if project is None or project.status != ProjectStatus.ACTIVE or not same_kind(project, GoalKind.HUNGER):
        return None
    if not any(o.id == project.active_objective_id and o.target == str(building_id) for o in project.objectives):
        return None
    return completed_project(project)


def inn_meal_offer(entity: "EntityState", building_id: int, current_tick: int) -> ResourceTransferIntent:
    """The paid meal at the inn: the row's price and relief and the end of the visit in one transfer. The caller has asked `service_admission` whether it is open to the body."""
    return ResourceTransferIntent(
        source_id=building_id, source_kind="TOWN_SERVICE", transfer_kind="EAT", is_group_required=True, **service_terms("EAT"),
        biological_upd=BiologicalUpdate(hunger_delta=-inn_meal().hunger_relief, last_meal_tick_set=current_tick),
        strategic_upd=_visit_end(entity, building_id))


@dataclass(frozen=True, slots=True)
class MealOffer:
    """What the meal asked for comes to now: where it is eaten, how close the eater must be, the transfer that is the whole meal, or the typed reason there is none.
    ``used`` is what it takes from a carcass; ``serves`` is True at an inn, which records a refusal."""

    position: tuple
    reach: Optional[float] = None  # None: the common reach of an action
    transfer: Optional[ResourceTransferIntent] = None
    reason: Optional[ReasonCode] = None
    used: Tuple[ItemStack, ...] = ()
    serves: bool = False


def _inn_offer(state: "AuthoritativeState", entity: "EntityState", building_id: int) -> Optional[MealOffer]:
    building = state.buildings.get(building_id)
    if building is None:
        return None
    if not building.functional or building.kind != "inn":
        return MealOffer(building.position, reason=ReasonCode.PLACE_CLOSED, serves=True)
    if not keeps_coin(entity) or not can_use_inn_meal(entity):  # an inn is no food source for such a body
        return MealOffer(building.position, reason=ReasonCode.SOURCE_MISSING, serves=True)
    if (refused := refusal_reason(entity, "EAT")) is not None:
        return MealOffer(building.position, reason=refused, serves=True)
    return MealOffer(building.position, transfer=inn_meal_offer(entity, building_id, state.tick), serves=True)


def _corpse_offer(state: "AuthoritativeState", entity: "EntityState", corpse_id: int, taken: Iterable[ItemStack]) -> Optional[MealOffer]:
    corpse = (state.corpses or {}).get(corpse_id)
    if corpse is None:
        return None
    left = replace(corpse, items=remove_stacks(list(corpse.items), list(taken)))
    meal = corpse_meal(entity, left, state.tick, state.entities.get(corpse.original_entity_id))
    if not meal:
        return MealOffer(corpse.position, reach=EAT_AT_CORPSE_REACH, reason=ReasonCode.SOURCE_DEPLETED)
    return MealOffer(corpse.position, reach=EAT_AT_CORPSE_REACH, transfer=meal[0], used=tuple(meal[0].items_remove))


def meal_offer(state: "AuthoritativeState", entity: "EntityState", target: ActionTarget, what: str = "",
               taken: Iterable[ItemStack] = ()) -> Optional[MealOffer]:
    """The one meal question, asked when a meal would start and again when it ends: from the bag (``target`` the body itself, ``what`` the item, any edible one when it names
    none), at the carcass or at the inn ``target`` names. ``taken`` is what other bodies took from a carcass this tick. None: the target is gone."""
    if target.sort is TargetSort.CORPSE:
        return _corpse_offer(state, entity, target.number, taken)
    if target.sort is TargetSort.BUILDING:
        return _inn_offer(state, entity, target.number)
    stacks = [s for s in entity.inventory.items if not what or s.item_id == what]
    meal = _unit_of(entity, stacks, entity.id, "CARRIED_FOOD", state.tick)
    position = entity.navigation.position
    return MealOffer(position, transfer=meal[0]) if meal else MealOffer(position, reason=ReasonCode.SOURCE_MISSING)

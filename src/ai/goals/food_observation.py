"""
src/ai/goals/food_observation.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES

The engine verdicts the cause record asks for, as reads: what a body knows of as food, why a meal or a loot was refused, and the TRUE food in
reach. OBSERVER ONLY: no scorer, pipeline phase or system imports this module (tests/architecture/test_cause_record_is_an_observer.py), it is
not imported from ``goals/__init__``, it draws no RNG and writes no simulation state.

Every function takes the PRIOR state and the body as it was there, never the live state: the spatial lookups keep their index on the state they
are given.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Iterator, List, Optional, Tuple

from src.ai.goals.ways import true_ways_in_reach, ways_in_reach
from src.core.items import food_class, food_hunger_recovery
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState
from src.engine.appraisal import can_eat_item
from src.engine.body_verdicts import refuses_body_kind, source_identity
from src.engine.carcass import RAW_MEAT_ITEM, corpse_take
from src.engine.domain.core_actions import EAT_AT_CORPSE_REACH, corpse_meal
from src.engine.known_places import (
    CLASS_BUILDING,
    CLASS_CARCASS,
    CLASS_NODE,
    UNKNOWN_BODY_KIND,
    KnownPlace,
    carcass_kind,
    every_standing_place,
    known_place_of,
    remembered_places_of,
    with_known_places,
)
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE
from src.engine.spatial_query import SpatialQueryService
from src.engine.tile_offer import first_takeable

PRESSING_HUNGER = ESCALATION_ONSET * HUNGER_LINE  # the hunger at which the pull escalates and a sleeper wakes
FOOD_TABOO, OUT_OF_REACH, NOTHING_EDIBLE, UNEXPLAINED = "food_taboo", "out_of_reach", "nothing_edible", "unexplained"


def distance_to(entity: EntityState, position: Tuple[float, float]) -> float:
    """Manhattan tiles from the body to ``position``."""
    here = entity.navigation.position
    return abs(position[0] - here[0]) + abs(position[1] - here[1])


def identity_of(entity: EntityState) -> Tuple[str, str]:
    """(species, culture) as the food taboos read them; culture is the faction id."""
    return species_of(entity), source_identity(entity)[0]


def known_food(entity: EntityState, state: AuthoritativeState) -> List[KnownPlace]:
    """Every place the body remembers and can use as food, nearest first (ties by place id). The public reader, with an ``accept`` that only collects."""
    found: List[KnownPlace] = []

    def collect(place: KnownPlace) -> bool:
        found.append(place)
        return True

    for place_class in (CLASS_BUILDING, CLASS_NODE, CLASS_CARCASS):
        known_place_of(state, entity, place_class, accept=collect)
    return sorted(found, key=lambda p: (distance_to(entity, p.position), p.place_id))


def refused_carcasses(entity: EntityState, state: AuthoritativeState) -> List[KnownPlace]:
    """Remembered carcasses whose kind the body's taboos forbid, nearest first."""
    places = [p for p in remembered_places_of(entity, CLASS_CARCASS) if refuses_body_kind(entity, p.place_kind.split(":", 1)[1])]
    return sorted(places, key=lambda p: (distance_to(entity, p.position), p.place_id))


def carried_food(entity: EntityState) -> List[dict]:
    """The carried stacks the body's diet can eat."""
    return [{"item": s.item_id, "quantity": s.quantity} for s in entity.inventory.items
            if food_hunger_recovery(s.item_id) > 0.0 and can_eat_item(entity, s.item_id)]


def open_ways(entity: EntityState, state: AuthoritativeState) -> List[str]:
    """What the hunger pull judges open to the body now."""
    return [way.value for way in ways_in_reach(entity, state)]


def true_food(entity: EntityState, state: AuthoritativeState) -> Tuple[List[str], List[KnownPlace]]:
    """The TRUE ways and places to eat, for a body that knows every standing place. Observer only: no scorer ever reads it."""
    places = every_standing_place(state)
    spatial = replace(entity.cognition.memory.spatial, known_places={})
    blank = replace(entity, cognition=replace(entity.cognition, memory=replace(entity.cognition.memory, spatial=spatial)))
    knows_all = with_known_places(blank, places, len(places))
    return [way.value for way in true_ways_in_reach(entity, state)], known_food(knows_all, state)


def hunger_corpse_target(entity: EntityState, state: AuthoritativeState) -> Optional[Any]:
    """The corpse the body was eating: the ``corpse_id`` of its held EAT task first, else the corpse its hunger objective names, else None."""
    payload = entity.task.payload or {}
    if payload.get("action") == "EAT":
        corpse_id = payload.get("corpse_id")
        held = (state.corpses or {}).get(corpse_id) if isinstance(corpse_id, int) else None
        if held is not None:
            return held
    return _objective_corpse(entity, state)


def _objective_corpse(entity: EntityState, state: AuthoritativeState) -> Optional[Any]:
    """The corpse the body's active hunger objective names, else None."""
    strategic = entity.strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    if project is None or project.kind != "hunger":
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if objective is None or objective.target_entity_id is not None or objective.target is None:
        return None
    try:
        return (state.corpses or {}).get(int(objective.target))
    except ValueError:
        return None


def corpse_meal_refusal(entity: EntityState, corpse: Any, state: AuthoritativeState) -> str:
    """Why a meal from ``corpse`` fails, asked in the order ``eat_at_corpse_update`` asks; ``unexplained`` when none of the three fits."""
    kind = carcass_kind(state, corpse).split(":", 1)[1]  # the species the corpse's original body had, read by the place reader
    if kind != UNKNOWN_BODY_KIND and refuses_body_kind(entity, kind or None):
        return FOOD_TABOO
    if distance_to(entity, corpse.position) > EAT_AT_CORPSE_REACH:
        return OUT_OF_REACH
    return UNEXPLAINED if corpse_meal(entity, corpse, state.tick) else NOTHING_EDIBLE


def loot_food(prior: AuthoritativeState, update: Any, bags_after: Dict[int, Any], corpses_after: Dict[int, Any]) -> Dict[Tuple[int, int], List[dict]]:
    """``(looter, corpse) -> food stacks`` for every accepted CORPSE loot of the tick. A looter is credited with what its bag gained, out of what left the
    body; one stock per body is counted down in the resolver's order (looter id), so the rows of one body never add up to more than left it."""
    left: Dict[int, Dict[str, int]] = {}
    found: Dict[Tuple[int, int], List[dict]] = {}
    for eid, corpse in _loots(prior, update, bags_after):
        if corpse.id not in left:
            left[corpse.id] = _left_the_body(corpse, corpses_after.get(corpse.id))
        held, holds = _quantities(prior.entities[eid].inventory.items), _quantities(bags_after[eid])
        took = {item: max(0, min(n, holds.get(item, 0) - held.get(item, 0))) for item, n in left[corpse.id].items()}
        left[corpse.id] = {item: n - took[item] for item, n in left[corpse.id].items()}
        found[(eid, corpse.id)] = [{"item": item, "quantity": n} for item, n in sorted(took.items()) if n > 0 and food_class(item) is not None]
    return found


def _loots(prior: AuthoritativeState, update: Any, bags_after: Dict[int, Any]) -> Iterator[Tuple[int, Any]]:
    """``(looter, corpse as it was)`` of every accepted CORPSE loot, in looter id order."""
    for eid in sorted(update.entity_updates or {}):
        for result in update.entity_updates[eid].intent_results or ():
            corpse = (prior.corpses or {}).get(result.source_id) if result.accepted and result.source_kind == "CORPSE" else None
            if corpse is not None and eid in bags_after:
                yield eid, corpse


def _left_the_body(before: Any, after: Any) -> Dict[str, int]:
    """Units per item that the body held and holds no more (all of them when the body is gone)."""
    still = _quantities(after.items) if after is not None else {}
    return {item: n - still.get(item, 0) for item, n in _quantities(before.items).items()}


def _quantities(stacks: Any) -> Dict[str, int]:
    """Units per item id over the stacks."""
    totals: Dict[str, int] = {}
    for stack in stacks:
        totals[stack.item_id] = totals.get(stack.item_id, 0) + stack.quantity
    return totals


def loot_refusal(entity: EntityState, update: Any, state: AuthoritativeState) -> Optional[Tuple[Any, int]]:
    """``(corpse, items left)`` for the corpse at the tile the body is headed for, when the taboo leaves meat on it; else None. The count is every item the take leaves, not only meat.
    Asks the router's own picker what comes first (tests/unit/ai/test_food_observation.py holds it to ``InteractionPhase._target_at``)."""
    upd = update.entity_updates.get(entity.id)
    target = entity.navigation.target
    if upd is not None and upd.navigation is not None and upd.navigation.target_set:
        target = upd.navigation.target_set
    if not target:
        return None
    chosen = first_takeable(state, entity, target)
    if chosen is not None and chosen not in state.corpses:
        return None
    mapped = SpatialQueryService.get_corpse_at(state, target)
    if mapped is None:
        return None
    # The corpse at the targeted tile is the one reported, also when the router then loots another corpse there (it is refused whole): the refusal belongs to the corpse the body went to.
    left = sum(s.quantity for s in mapped.items) - sum(s.quantity for s in corpse_take(entity, state, mapped).items)
    if left <= 0 or not any(s.item_id == RAW_MEAT_ITEM for s in mapped.items):
        return None
    return mapped, int(left)

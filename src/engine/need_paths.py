"""
Advisory need-path integrity report (SURV-06, SURV-05).

For each kind populated in a compiled world, reports whether the kind's declared needs have a path:
- hunger (a level other than ``none``): a meal place, i.e. at least one ``inn`` building, and how far
  the farthest subject of the kind is from the nearest one. Eating carried food needs no building, so
  the meal place is the declared PLACE path.
- hunger, forage: a food node, i.e. a resource node whose yield is food (``hunger_recovery`` above zero),
  harvested through the ordinary harvest path and eaten as carried food. It counts as a path for a
  hungering kind only for the food its body diet can eat (decision 44: a person has no path from plant cover,
  a grazer has none from raw meat); an undeclared diet eats any food.
- hunger, prey: a body of another kind that the body can eat (``can_eat``). Whether it could win the fight is not asked.
- on foot (``cut_off``): the hungry bodies that can walk to no meal place, no food node and no prey (``walking_areas``).
  Food another body carries does not count, and neither does whether the body can pay at the inn today.
- a pair (``pair``): for a kind that breeds, at least two bodies that are not elders in one walking area.
- rest: rough sleep in place needs no building (SURV-06), so every kind with a sleep need always has a
  path; the report records it for completeness.

This is advisory: it never raises and never blocks assembly (the row-11 precedent). The report is a
pure read of the compiled state.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

from src.core.items import food_hunger_recovery
from src.core.species import species_of
from src.core.state import LifeStage
from src.engine.appraisal import can_use_inn_meal, kind_can_eat_item
from src.engine.biological_needs import PERSON_FALLBACK_PROFILE_ID, profile_id_for
from src.engine.body_verdicts import can_eat
from src.engine.serves import keeps_coin
from src.engine.walking_areas import Tile, neighbours, walking_areas

_HUNGERLESS = ("none", "undeclared")
_ONE_AREA: FrozenSet[int] = frozenset((0,))  # a world with no extent: nothing is called unreachable


@dataclass(frozen=True)
class _Body:
    """A living body of one kind and the walking areas it stands in."""

    kind: str
    entity: Any
    areas: FrozenSet[int]


@dataclass(frozen=True)
class _Ground:
    """What one report reads of the world's places: the walking areas, the inns and the food nodes."""

    areas: Dict[Tile, int]
    inns: List[Any]
    food_nodes: List[Any]


def _nearest_inn_distance(state: Any, position: Tuple[float, float]) -> Optional[float]:
    distances = [abs(b.position[0] - position[0]) + abs(b.position[1] - position[1])
                 for b in state.buildings.values() if b.kind == "inn"]
    return min(distances) if distances else None


def _is_food_node(node: Any) -> bool:
    return food_hunger_recovery(node.yields_item) > 0.0


def _nearest_food_node_distance(food_nodes: List[Any], position: Tuple[float, float]) -> Optional[float]:
    distances = [abs(n.position[0] - position[0]) + abs(n.position[1] - position[1]) for n in food_nodes]
    return min(distances) if distances else None


def _kind_of(entity: Any, profile_id: Optional[str]) -> str:
    return species_of(entity) or ("person" if profile_id == PERSON_FALLBACK_PROFILE_ID else "undeclared")


def _tile_of(position: Tuple[float, float]) -> Tile:
    return (int(position[0]), int(position[1]))


def _touching(areas: Dict[Tile, int], position: Tuple[float, float]) -> FrozenSet[int]:
    """The areas with a tile on or beside `position`."""
    tile = _tile_of(position)
    return frozenset(areas[t] for t in (tile, *neighbours(tile)) if t in areas)


def _body_areas(areas: Dict[Tile, int], position: Tuple[float, float]) -> FrozenSet[int]:
    if not areas:
        return _ONE_AREA
    here = areas.get(_tile_of(position))
    return _touching(areas, position) if here is None else frozenset((here,))


def _walks_to_food(body: _Body, ground: _Ground, prey: List[_Body]) -> bool:
    """`prey` are the bodies this body can eat."""
    if keeps_coin(body.entity) and can_use_inn_meal(body.entity) and any(body.areas & _touching(ground.areas, b.position) for b in ground.inns):
        return True
    species_id = species_of(body.entity)
    if any(body.areas & _touching(ground.areas, n.position) for n in ground.food_nodes if kind_can_eat_item(species_id, n.yields_item)):
        return True
    return any(body.areas & other.areas for other in prey)


def _has_pair(members: List[_Body], catalog: Any) -> Any:
    """``not_needed`` for a kind with no births, else whether two bodies that are not elders stand in one area."""
    species_id = species_of(members[0].entity) if members else None
    species = catalog.get_species(species_id) if species_id else None
    if species is None or species.reproduction_profile is None:
        return "not_needed"
    seen: set[int] = set()
    for body in members:
        if body.entity.identity.life_stage == LifeStage.ELDER:
            continue
        if seen & body.areas:
            return True
        seen |= body.areas
    return False


def _new_row(kind: str, profile_id: Optional[str], profile: Any) -> Dict[str, Any]:
    needs = profile.needs if profile else {}
    level = (lambda key: needs.get(key, "none")) if profile else (lambda key: "undeclared")
    return {"kind": kind, "subjects": 0, "need_profile": profile_id, "hunger": level("hunger"),
            "sleep": level("sleep"), "max_inn_distance": None, "max_food_node_distance": None, "food_nodes": 0}


def _advisory(row: Dict[str, Any], no_source: bool, living: int) -> str:
    notes = []
    if row["kind"] == "undeclared":
        notes.append("undeclared kind: content defect (SURV-05)")
    elif no_source:
        notes.append("hungers but the world has no inn, no food node and no prey")
    if row["cut_off"]:
        notes.append(f"{row['cut_off']} of {living} bodies can walk to no food")
    if row["pair"] is False:
        notes.append("no pair that could have young")
    return "; ".join(notes)


def _finish_row(row: Dict[str, Any], inns: int, world_food_nodes: int, has_prey: bool, living: int) -> Dict[str, Any]:
    food_nodes = row.pop("food_nodes")  # the nodes this kind can eat
    hungers = row["hunger"] not in _HUNGERLESS
    has_source = inns > 0 or food_nodes > 0 or has_prey
    row["inns_in_world"] = inns
    row["food_nodes_in_world"] = world_food_nodes
    row["hunger_path"] = has_source if hungers else "not_needed"
    row["rest_path"] = "rough_sleep" if row["sleep"] not in _HUNGERLESS else "not_needed"
    row["advisory"] = _advisory(row, hungers and not has_source, living)
    return row


def _widen(row: Dict[str, Any], key: str, distance: Optional[float]) -> None:
    """Keep the largest distance seen for `key` on the row."""
    if distance is not None and (row[key] is None or distance > row[key]):
        row[key] = distance


def _check_on_foot(row: Dict[str, Any], members: List[_Body], bodies: List[_Body], ground: _Ground) -> bool:
    """Set ``cut_off`` on a hungry kind's row; return whether any of its bodies has prey anywhere in the world."""
    has_prey = False
    for body in members:
        prey = [o for o in bodies if o.kind != body.kind and can_eat(body.entity, o.entity)]
        has_prey = has_prey or bool(prey)
        if ground.areas and not _walks_to_food(body, ground, prey):
            row["cut_off"] += 1
    return has_prey


def _add_subject(entity: Any, catalog: Any, groups: Dict[str, Dict[str, Any]], members: Dict[str, List[_Body]],
                 areas: Dict[Tile, int]) -> Dict[str, Any]:
    """Count `entity` on its kind's row (made on first sight) and, when it lives, among the kind's bodies."""
    profile_id = profile_id_for(entity, catalog)
    kind = _kind_of(entity, profile_id)
    profile = catalog.get_need_profile(profile_id) if profile_id else None
    row = groups.setdefault(kind, _new_row(kind, profile_id, profile))
    row["subjects"] += 1
    living = members.setdefault(kind, [])
    if entity.combat.alive and entity.lifecycle.active:
        living.append(_Body(kind, entity, _body_areas(areas, entity.navigation.position)))
    return row


def _measure(row: Dict[str, Any], state: Any, entity: Any, food_nodes: List[Any]) -> None:
    """The straight-line distances of a hungry kind's row, widened by one subject."""
    eatable = [n for n in food_nodes if kind_can_eat_item(species_of(entity), n.yields_item)]
    row["food_nodes"] = len(eatable)
    _widen(row, "max_inn_distance", _nearest_inn_distance(state, entity.navigation.position))
    _widen(row, "max_food_node_distance", _nearest_food_node_distance(eatable, entity.navigation.position))


def need_path_report(state: Any, catalog: Any) -> List[Dict[str, Any]]:
    """One row per kind (species id, or ``person`` for a species-less civil role) populated in `state`."""
    groups: Dict[str, Dict[str, Any]] = {}
    members: Dict[str, List[_Body]] = {}
    areas = walking_areas(state)
    food_nodes = [n for n in state.resource_nodes.values() if _is_food_node(n)]
    for entity in state.entities.values():
        row = _add_subject(entity, catalog, groups, members, areas)
        if row["hunger"] not in _HUNGERLESS:
            _measure(row, state, entity, food_nodes)
    ground = _Ground(areas, [b for b in state.buildings.values() if b.kind == "inn"], food_nodes)
    bodies = [body for kind_members in members.values() for body in kind_members]
    rows = []
    for kind in sorted(groups):
        row = groups[kind]
        row["cut_off"] = 0
        row["pair"] = _has_pair(members[kind], catalog)
        has_prey = row["hunger"] not in _HUNGERLESS and _check_on_foot(row, members[kind], bodies, ground)
        rows.append(_finish_row(row, len(ground.inns), len(food_nodes), has_prey, len(members[kind])))
    return rows

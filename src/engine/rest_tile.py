"""Where a body with no usable bed rests (TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR, divergence 2.319), and where an idle body on a door tile steps to
(TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS).

A body is never sent to rest where its rest is refused, nor onto a door tile (an orthogonal neighbour of a building tile), nor onto land that harms it (`land_hazard.hazard_rate`).
The goals ask `rest_tile_for`; the REST act asks `may_rest_at`, so both read the one refusal test (`building_services.no_bed_in_reach`). The tactical pass asks `on_a_door` and `tile_off_the_doors`,
which use the same tile search, and `harms_more_than_here` before it takes up a fighting place it does not need. Reads only: no state is written and no RNG drawn.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from src.content_semantics.land_hazard import hazard_rate
from src.core.cognition import CLASS_BUILDING, known_places_of
from src.core.lodging_rules import is_lodged
from src.core.navigation_purpose import (
    TargetPurpose,
    objective_walk_purpose,
    stored_purpose,
)
from src.core.strategic import (
    LEAVE_SPOT_TARGET_ID,
    REST_SPOT_TARGET_ID,
    GoalKind,
    ObjectiveStatus,
)
from src.engine.building_services import no_bed_in_reach
from src.engine.legality import static_obstruction
from src.engine.lodging import nearest_tile
from src.engine.perceived_neighbours import uncapped_perceived
from src.engine.serves import sign_held_against
from src.engine.sleep_debt import SLEEP_DEBT, is_asleep
from src.engine.spatial_query import SpatialQueryService
from src.engine.way_in_range import way_in_range
from src.strategy.destination_suppression import destination_open

Tile = Tuple[int, int]
Position = Tuple[float, float]

HARD_CLEARANCE = 1  # "not a door tile": the part of the rule that is never given up


def _distance(a: Tile, b: Tile) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _clear_of(tile: Tile, buildings: Iterable[Tile], clearance: int) -> bool:
    """True when ``tile`` is at least ``clearance`` tiles from every door tile of ``buildings``: a door is one step from its building, so no building may be within ``clearance``."""
    return all(_distance(tile, b) > clearance for b in buildings)


def _true_buildings_near(state: Any, tile: Tile, radius: int) -> List[Tile]:
    """The building tiles within ``radius`` of ``tile``, as they are (what a body standing there has beside it)."""
    around = ((tile[0] + dx, tile[1] + dy) for dx in range(-radius, radius + 1) for dy in range(abs(dx) - radius, radius - abs(dx) + 1))
    return [t for t in around if SpatialQueryService.get_building_at(state, t) is not None]


def _harmless(state: Any, entity: Any, tile: Tile, known: Dict[str, bool]) -> bool:
    """True when the land of ``tile`` takes no health from ``entity``. ``known`` keeps the answer per region for the caller's one search."""
    region = SpatialQueryService.get_region_at(state, tile)
    if region is None:
        return True
    answer = known.get(region.id)
    if answer is None:
        answer = known[region.id] = hazard_rate(region, entity) <= 0.0
    return answer


def may_rest_at(state: Any, entity: Any, tile: Tile, clearance: int = HARD_CLEARANCE) -> bool:
    """True when ``entity``, standing on ``tile``, may rest there: its REST is not refused, the tile has ``clearance`` from every door beside it and its land does not harm the body."""
    return (
        no_bed_in_reach(state, entity, tile) is None
        and _clear_of(tile, _true_buildings_near(state, tile, clearance), clearance)
        and _harmless(state, entity, tile, {})
    )


def on_a_door(state: Any, tile: Tile) -> bool:
    """True when ``tile`` is a door tile: one step from a building."""
    return not _clear_of(tile, _true_buildings_near(state, tile, HARD_CLEARANCE), HARD_CLEARANCE)


class _Elsewhere:
    """The test of a tile to walk to. It knows only what the subject does: the buildings it remembers and the bodies it perceives (the true map for what can never be stood on, as every walk)."""

    def __init__(self, state: Any, entity: Any, here: Tile, kind: Any) -> None:
        self.state, self.entity = state, entity
        self.purpose = objective_walk_purpose(kind)
        self.remembered = [(int(p.position[0]), int(p.position[1])) for p in known_places_of(entity, CLASS_BUILDING)]
        self.bodies: Set[Tile] = {(int(b.navigation.position[0]), int(b.navigation.position[1])) for b in uncapped_perceived(entity, state) if b.combat.alive}
        self.ranged = way_in_range(entity, here)  # a body already outside its range is not limited by it
        self.land: Dict[str, bool] = {}

    def allows(self, tile: Tile, clearance: int) -> bool:
        return (
            _clear_of(tile, self.remembered, clearance)
            and tile not in self.bodies
            and static_obstruction(tile, self.state) is None
            and (not self.ranged or way_in_range(self.entity, tile))
            and destination_open(self.entity, tile, self.state.tick, self.purpose)
            and _harmless(self.state, self.entity, tile, self.land)
        )

    def may_head_for(self, tile: Tile) -> bool:
        """True when a known place at ``tile`` is worth walking to for a rest: in the subject's range, not given up, on harmless land."""
        return way_in_range(self.entity, tile) and destination_open(self.entity, tile, self.state.tick, self.purpose) and _harmless(self.state, self.entity, tile, self.land)

    def nearest(self, here: Tile, clearance: int) -> Optional[Tile]:
        return nearest_tile(here, lambda t: self.allows(t, clearance), 1, SLEEP_DEBT.rest_search)


def tile_off_the_doors(state: Any, entity: Any, purpose: TargetPurpose) -> Optional[Position]:
    """The allowed tile with the data clearance from every door that ``entity`` steps to for a ``purpose`` walk: the one it already walks to for that purpose, else the nearest. None when the search
    has none; there is no fallback to a smaller clearance."""
    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    search = _Elsewhere(state, entity, here, purpose.project_kind)
    clearance = SLEEP_DEBT.door_clearance
    walked = entity.navigation.target
    if walked is not None and stored_purpose(entity) == purpose and search.allows((int(walked[0]), int(walked[1])), clearance):
        return (float(walked[0]), float(walked[1]))
    found = search.nearest(here, clearance)
    return None if found is None else (float(found[0]), float(found[1]))


def _walked_to(entity: Any, kind: Any, target_id: str = REST_SPOT_TARGET_ID) -> Optional[Tile]:
    """The tile the subject's current ``kind`` project already walks to as its ``target_id``, or None."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if project is None or project.kind != kind:
        return None
    for objective in project.objectives:
        if objective.id == project.active_objective_id and objective.status == ObjectiveStatus.ACTIVE and objective.target == target_id and objective.target_position:
            return (int(objective.target_position[0]), int(objective.target_position[1]))
    return None


def _known_harmless_place(search: _Elsewhere, here: Tile) -> Optional[Position]:
    """The nearest place the subject knows of, for a body on land that harms it with no tile to take: its home or a building it remembers, on harmless land, open to it and not held, by the
    remembered sign, by a faction hostile to it. None on harmless land or with no such place. The place itself may be a building: it is where to walk, and the tile is named once on harmless land.
    Which land harms is read from the region as it is now (a place record stores no hazard)."""
    entity = search.entity
    if _harmless(search.state, entity, here, search.land):
        return None
    places = [p.position for p in known_places_of(entity, CLASS_BUILDING) if not sign_held_against(entity, p.seen_state)]
    if entity.navigation.home_position is not None:
        places.append(entity.navigation.home_position)
    tiles = [tile for tile in ((int(x), int(y)) for x, y in places) if search.may_head_for(tile)]
    if not tiles:
        return None
    x, y = min(tiles, key=lambda t: (_distance(here, t), t[1], t[0]))
    return (float(x), float(y))


def _walked_or_nearest(search: _Elsewhere, here: Tile, walked: Optional[Tile], clearance: int) -> Optional[Tile]:
    """The tile already walked to while it is still allowed, else the nearest allowed one of the search."""
    return walked if walked is not None and search.allows(walked, clearance) else search.nearest(here, clearance)


def land_harms(state: Any, entity: Any) -> bool:
    """True when the land under ``entity`` takes health from it."""
    return not _harmless(state, entity, (int(entity.navigation.position[0]), int(entity.navigation.position[1])), {})


def harms_more_than_here(state: Any, entity: Any, place: Position) -> bool:
    """True when the land at ``place`` takes more health from ``entity`` per tick than the land it stands on: a body takes up no place there that it does not need."""
    there = SpatialQueryService.get_region_at(state, (int(place[0]), int(place[1])))
    if there is None:
        return False
    here = SpatialQueryService.get_region_at(state, (int(entity.navigation.position[0]), int(entity.navigation.position[1])))
    return hazard_rate(there, entity) > (0.0 if here is None else hazard_rate(here, entity))


def harmless_tile_near(state: Any, entity: Any) -> Optional[Position]:
    """The tile a body walks to off land that harms it: the one it already walks to for that, else the nearest of the rest tile search (never a door tile), else the nearest harmless place it
    knows of. None on harmless land, and when there is nothing."""
    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    if not land_harms(state, entity):
        return None
    search = _Elsewhere(state, entity, here, GoalKind.LEAVE_LAND)
    walked = _walked_to(entity, GoalKind.LEAVE_LAND, LEAVE_SPOT_TARGET_ID)
    for clearance in (SLEEP_DEBT.door_clearance, HARD_CLEARANCE):
        found = _walked_or_nearest(search, here, walked, clearance)
        if found is not None:
            return (float(found[0]), float(found[1]))
    return _known_harmless_place(search, here)


def rest_tile_for(state: Any, entity: Any, kind: Any) -> Optional[Position]:
    """The tile a subject with no usable bed rests on for a ``kind`` goal: its own, else the one it already walks to, else the nearest allowed; a body on land that harms it with none of these gets the
    nearest harmless place it knows of. None when there is nothing, so the goal is not offered.

    The data clearance is asked of the whole search first; only when no tile has it is the bare "not a door tile" asked. Land that harms the body is never taken. A sleeping or lodged subject keeps its place."""
    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    own = (float(here[0]), float(here[1]))
    if is_asleep(entity) or is_lodged(entity):
        return own
    elsewhere: Optional[_Elsewhere] = None
    for clearance in (SLEEP_DEBT.door_clearance, HARD_CLEARANCE):
        if may_rest_at(state, entity, here, clearance):
            return own
        elsewhere = elsewhere or _Elsewhere(state, entity, here, kind)
        found = _walked_or_nearest(elsewhere, here, _walked_to(entity, kind), clearance)
        if found is not None:
            return (float(found[0]), float(found[1]))
    return None if elsewhere is None else _known_harmless_place(elsewhere, here)

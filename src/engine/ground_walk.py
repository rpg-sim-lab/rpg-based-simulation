"""The walk over unseen cells for a body that searches with no need behind it: which cell it goes to next, and whether any is left.

The cells, their tiers and their marks are ``search_cells``'; this module only orders them toward where the body knows least and passes over a refused way. Pure reads: no random number, nothing
written (the marks are written by ``KnownPlacesPhase`` only)."""
from __future__ import annotations

from collections import Counter
from typing import Any, Callable, Optional, Tuple

from src.content.perception_settings import PerceptionSettings, perception_settings
from src.core.cognition import CLASS_SIGHTING, PLACE_ID_PREFIX, known_places_of
from src.core.navigation_purpose import TargetPurpose
from src.engine.known_places import PROBE_NIGHT, PROBE_OK, walk_probe
from src.engine.land_cost import health_lost_on_way
from src.engine.rest_tile import ground_harms, harmless_tile_near, land_harms
from src.engine.search_cells import (
    Cell,
    cell_centre,
    cell_of,
    is_swept,
    next_search_target,
)
from src.engine.starvation import STARVING_LINE
from src.strategy.destination_suppression import propose_target

Position = Tuple[float, float]


def compass_sector(origin: Position, point: Position) -> Tuple[int, int]:
    """Which of the eight compass directions ``point`` lies in from ``origin``, as (east-west, north-south) signs; (0, 0) for the origin itself. An axis takes a point at least twice as far along it
    as across it."""
    dx, dy = point[0] - origin[0], point[1] - origin[1]
    east = 0 if abs(dy) >= 2 * abs(dx) else (1 if dx > 0 else -1)
    south = 0 if abs(dx) >= 2 * abs(dy) else (1 if dy > 0 else -1)
    return (east, south)


def least_known_order(state: Any, body: Any, settings: PerceptionSettings) -> Callable[[Cell], Tuple[int, float, int, int]]:
    """Cells ordered by how much the body already knows in their direction (unexpired marks plus known places in the same compass sector), then distance, then (cy, cx)."""
    side, now, forget = settings.search_cell_tiles, int(state.tick), settings.search_cell_forget_ticks
    here = (float(body.navigation.position[0]), float(body.navigation.position[1]))
    spatial = body.cognition.memory.spatial
    held: Counter[Tuple[int, int]] = Counter(compass_sector(here, cell_centre(c, side)) for c in spatial.swept_cells if is_swept(spatial, c, now, forget))
    held.update(compass_sector(here, p.position) for place_class in PLACE_ID_PREFIX if place_class != CLASS_SIGHTING for p in known_places_of(body, place_class))

    def order(cell: Cell) -> Tuple[int, float, int, int]:
        centre = cell_centre(cell, side)
        return (held[compass_sector(here, centre)], abs(centre[0] - here[0]) + abs(centre[1] - here[1]), cell[1], cell[0])

    return order


def _bearable_ground(state: Any, body: Any) -> Callable[[Position], bool]:
    """The test of a walk onto harmful ground: true when the body is past the starving line, or the way there and back to harmless ground takes less health than it has. A body already on harmful ground counts its way
    to the harmless ground near it too, and with none known it bears no such walk."""
    if body.biological.hunger >= STARVING_LINE:
        return lambda tile: True
    first = 0.0
    if land_harms(state, body):
        home = harmless_tile_near(state, body)
        if home is None:
            return lambda tile: False
        first = health_lost_on_way(body, state, home, 0, None)
    return lambda tile: first + 2.0 * health_lost_on_way(body, state, tile, 0, None) < body.combat.hp   # there, and back the way it came


def harmless_first_target(state: Any, body: Any, settings: PerceptionSettings, usable: Callable[[Position], bool],
                          rank: Optional[Callable[[Cell], Any]] = None) -> Optional[Tuple[Optional[Position], bool]]:
    """``next_search_target`` taking ground that does not harm the body first, in any tier; only with none left the harmful ground it can still bear (``_bearable_ground``). On harmless land it is that function."""
    found = next_search_target(state, body, settings, rank=rank, usable=lambda t: not ground_harms(body, state, t) and usable(t))
    if found is None or not found[1]:
        return found
    bearable = _bearable_ground(state, body)
    return next_search_target(state, body, settings, rank=rank, usable=lambda t: ground_harms(body, state, t) and usable(t) and bearable(t))


def searched_game(state: Any, body: Any, game: Position, found: Optional[Tuple[Optional[Position], bool]]) -> bool:
    """True when the remembered game at ``game`` is walked to before the cell ``found``: harmless ground, or harmful ground the body can bear while no harmless cell is left."""
    if not ground_harms(body, state, game):
        return True
    return _bearable_ground(state, body)(game) and (found is None or found[0] is None or ground_harms(body, state, found[0]))


def next_leg(state: Any, body: Any, purpose: TargetPurpose) -> Optional[Position]:
    """The target of the next cell to walk to, in the nearest tier with an unswept cell whose way ``purpose`` is not refused; None when there is none."""
    settings = perception_settings()
    tick = int(state.tick)
    found = harmless_first_target(state, body, settings, lambda t: propose_target(body, t, tick, purpose) is not None, rank=least_known_order(state, body, settings))
    return None if found is None else found[0]


def held_leg(state: Any, body: Any, purpose: TargetPurpose, leg: Position) -> Optional[Position]:
    """``leg`` while its cell is unswept and its way is not refused, so the direction does not flicker; else the next leg."""
    settings = perception_settings()
    tick = int(state.tick)
    cell = cell_of(leg, settings.search_cell_tiles)
    if not is_swept(body.cognition.memory.spatial, cell, tick, settings.search_cell_forget_ticks) and propose_target(body, leg, tick, purpose) is not None:
        return leg
    return next_leg(state, body, purpose)


def can_see_to_search(state: Any, body: Any, classes: Tuple[str, ...]) -> bool:
    """True when a cell walked now would be marked: the body sees to search for its food and for ``classes``."""
    return walk_probe(state, body, perception_settings(), classes) in (PROBE_OK, PROBE_NIGHT)


def ground_remains(state: Any, body: Any, purpose: TargetPurpose, leg: Position, classes: Tuple[str, ...]) -> bool:
    """True while the body can see to search and the held leg or another cell is left to walk to (``strategy.errand.GroundRemains``). No cell is ranked while the held one is unswept."""
    return can_see_to_search(state, body, classes) and held_leg(state, body, purpose, leg) is not None

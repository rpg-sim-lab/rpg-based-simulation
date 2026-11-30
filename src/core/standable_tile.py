"""Whether a tile can ever be stood on (Bible 06; LAW-POSITION-IN-WORLD): the one test for a body's tile, read by movement legality, lodging and the spawn search.

Moved here from `src/engine/legality.py` (TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON) so the spawn search in `src/systems` can use it without importing the engine
(contract phase18). It reads only core: the world extent, the state's terrain, blocked tiles and buildings. `src/engine/legality.py` re-exports it under its existing names.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

from src.core.enums import ReasonCode
from src.core.region_resolution import is_inside_world


def static_obstruction(target_grid_pos: Tuple[int, int], state_or_context: Any) -> Optional[ReasonCode]:
    """The reason a tile can never be stood on (outside the world, wall, blocked, a building), or None.

    0. The world's extent: a tile outside every declared region is not part of the world (Bible 06).
    Logic ID: COMB-253 (Movement tests include invalid terrain vs occupied terrain distinction)
    1. Static Terrain (WALL / blocked_tiles)
    2. Buildings (Solid structures); uses the building_tiles map for O(1) when available, else scans."""
    if not is_inside_world(state_or_context, target_grid_pos):
        return ReasonCode.OUT_OF_BOUNDS
    terrain_map = getattr(state_or_context, 'terrain', {})
    if terrain_map.get(target_grid_pos) == "WALL":
        return ReasonCode.PATH_NOT_FOUND
    if target_grid_pos in getattr(state_or_context, 'blocked_tiles', set()):
        return ReasonCode.PATH_NOT_FOUND
    building_tiles = getattr(state_or_context, 'building_tiles', None)
    if building_tiles is not None:
        return ReasonCode.BUILDING_OBSTRUCTION if target_grid_pos in building_tiles else None
    for b in getattr(state_or_context, 'buildings', {}).values():
        if (int(b.position[0]), int(b.position[1])) == target_grid_pos:
            return ReasonCode.BUILDING_OBSTRUCTION
    return None

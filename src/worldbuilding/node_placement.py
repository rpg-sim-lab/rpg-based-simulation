"""Where a resource node stands: the tile its recipe declares, or a seeded draw (Bible 06 section 3)."""
from __future__ import annotations

from typing import Any, Dict, Optional, Set

from src.core.enums import Domain
from src.worldassembly.region_precedence import first_region_at
from src.worldbuilding.schema import InvalidWorldSpecError, WorldSpec

RESOURCE_PLACEMENT_OWNED_BY_DECLARED_REGION = "owned_by_declared_region"  # the default for every recipe node kind
RESOURCE_PLACEMENT_UNIFORM = "uniform"  # opt-out: any tile of the declared region's bounding box, owned or not
RESOURCE_PLACEMENT_ATTEMPTS = 64


def draw_tile_owned_by(rng: Any, node_id: int, ordered_regions: Any, region_id: str, bounds: tuple) -> Optional[tuple]:
    """The first draw whose tile the declared region OWNS by region precedence (the placement of every recipe node kind unless it opts out with `placement: uniform`), else None (at most ``RESOURCE_PLACEMENT_ATTEMPTS`` draws).

    Attempt 0 is the same draw every kind makes (sub ids 0 and 1 of the node's seeded stream), so a tile that is owned from the start is
    the tile the uniform rule would have picked; later attempts use the next sub ids of the same stream.
    """
    return draw_free_tile(rng, node_id, ordered_regions, (region_id, bounds), ())


def draw_free_tile(rng: Any, node_id: int, ordered_regions: Any, owner_region: tuple, taken: Any) -> Optional[tuple]:
    """``draw_tile_owned_by`` for ``owner_region`` = (region id, bounds), also skipping a draw on a tile a node already stands on (``taken``), like a
    draw the region does not own, so two nodes never share a tile (LAW-SPAWN-OCCUPANCY); a draw that does not collide is the same draw as before."""
    region_id, (min_x, min_y, max_x, max_y) = owner_region
    for attempt in range(RESOURCE_PLACEMENT_ATTEMPTS):
        x = rng.get_int(Domain.WORLD, 0, node_id, min_x, max_x, sub_id=2 * attempt)
        y = rng.get_int(Domain.WORLD, 0, node_id, min_y, max_y, sub_id=2 * attempt + 1)
        owner = first_region_at(ordered_regions, x, y)
        if owner is not None and owner.id == region_id and (x, y) not in taken:
            return x, y
    return None


def written_node_tiles(spec: WorldSpec) -> Set[tuple]:
    """The tiles written for resource nodes. A tile the node's declared region does not own, or one written for two nodes, is a compile error."""
    tiles: Dict[tuple, str] = {}
    for node in spec.resources:
        if node.position is None:
            continue
        tile = (node.position[0], node.position[1])
        owner = first_region_at(spec.regions, *tile)
        if owner is None or owner.id != node.region:
            raise InvalidWorldSpecError(f"world '{spec.world_id}': resource '{node.id}' is written on tile {tile}, which region '{node.region}' does not own")
        if tile in tiles:
            raise InvalidWorldSpecError(f"world '{spec.world_id}': resources '{tiles[tile]}' and '{node.id}' are both written on tile {tile}")
        tiles[tile] = node.id
    return set(tiles)

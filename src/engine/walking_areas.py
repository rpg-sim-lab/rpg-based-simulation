"""
Walking areas: which tiles of a world are joined on foot.

A pure read of the state, one flood fill over the world extent (four neighbours, `static_obstruction` as the one test
of a tile). Used by the advisory need-path report; nothing in the tick reads it.
Today only building tiles block a compiled world (a river is walked slowly), so most worlds are one area.
"""
from __future__ import annotations

from math import ceil, floor
from typing import Any, Dict, Set, Tuple

from src.core.region_resolution import world_extent
from src.core.standable_tile import static_obstruction

Tile = Tuple[int, int]


def neighbours(tile: Tile) -> Tuple[Tile, Tile, Tile, Tile]:
    """The four tiles beside `tile`."""
    x, y = tile
    return ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))


def _standable_tiles(state: Any) -> Set[Tile]:
    extent = world_extent(state)
    if extent is None:
        return set()
    x_min, y_min, x_max, y_max = extent
    return {(x, y)
            for x in range(ceil(x_min), floor(x_max) + 1)
            for y in range(ceil(y_min), floor(y_max) + 1)
            if static_obstruction((x, y), state) is None}


def walking_areas(state: Any) -> Dict[Tile, int]:
    """Tile -> area number for every tile that can be stood on. Empty for a world with no declared extent."""
    unvisited = _standable_tiles(state)
    areas: Dict[Tile, int] = {}
    area = 0
    for start in sorted(unvisited):
        if start not in unvisited:
            continue
        unvisited.remove(start)
        frontier = [start]
        while frontier:
            tile = frontier.pop()
            areas[tile] = area
            for near in neighbours(tile):
                if near in unvisited:
                    unvisited.remove(near)
                    frontier.append(near)
        area += 1
    return areas

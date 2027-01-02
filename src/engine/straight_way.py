"""The straight way between two tiles, as a price reads it (Bible ch04): an L-shaped line walked one neighbour at a time, never the planned path. The land price and the
danger price share it, so the two speak of the same way. Pure arithmetic."""
from __future__ import annotations

from typing import Iterator, Optional, Tuple

Tile = Tuple[int, int]


def tiles(start: Tile, end: Tile, limit: Optional[float]) -> Iterator[Tile]:
    """The tiles stepped onto along the straight way from ``start`` to ``end``, one of the four neighbours at a time, as far as ``limit`` tiles along either axis (None: the whole way)."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    steps = abs(dx) + abs(dy)
    for i in range(1, steps + 1):
        across = (abs(dx) * i + steps // 2) // steps
        x = start[0] + (across if dx >= 0 else -across)
        y = start[1] + (i - across if dy >= 0 else across - i)
        if limit is not None and (abs(x - start[0]) > limit or abs(y - start[1]) > limit):
            return
        yield (x, y)

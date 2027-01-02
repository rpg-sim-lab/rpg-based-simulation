"""How much land the creatures of one run discovered, summed from its review record. No ``src`` import.

The map is cut into squares of ``square_tiles`` x ``square_tiles`` tiles; only a square with a tile that has terrain counts. ``ExploreSum`` is fed once
per tick, tick 0 included, with every living body as ``(body id, species, goal name or None, position)``. The first position seen of a body gives
its start square, which never counts for that body. From tick 1 on a living body in another square has visited it; a square is entered first by the
first body that visits it (on one tick the lower id), and counts as curious when that body's goal on that tick is ``curious_goal``. A named place (a
building or a resource node of the header) is reached when a body, on a tick in which its position changed, stands on its tile or on one of the four
beside it. Summary: ``{"square_tiles": n, "squares": n, "visited": n, "visited_at": [[tick, squares], ...], "curious_first": n, "places": n,
"reached_at": [[tick, places], ...], "kinds": {species: {"visited": n, "per_body": [squares of each body, sorted]}}}``. The two curves hold the
ticks of ``curve_ticks`` that the run lasted to, cumulative.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import (
    Any,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Sequence,
    Set,
    Tuple,
)

Tile = Tuple[int, int]
BESIDE = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))


@dataclass
class _Body:
    species: str
    start: Tile
    at: Tile
    visited: Set[Tile] = field(default_factory=set)


class ExploreSum:
    """The running sum over one record."""

    def __init__(self, world: Mapping[str, Any], square_tiles: int, curve_ticks: Sequence[int], curious_goal: str) -> None:
        self.square_tiles = square_tiles
        self.curve_ticks = tuple(curve_ticks)
        self.curious_goal = curious_goal
        self.squares = self._walkable(world["terrain"])
        places = [*world["buildings"], *world["nodes"]]
        self.places = len(places)
        self.near: Dict[Tile, List[int]] = {}  # tile -> the places it reaches
        for index, place in enumerate(places):
            x, y = self._tile(place["position"])
            for dx, dy in BESIDE:
                self.near.setdefault((x + dx, y + dy), []).append(index)
        self.bodies: Dict[int, _Body] = {}
        self.entered: Dict[Tile, int] = {}  # square -> the tick of its first visit
        self.reached: Dict[int, int] = {}  # place -> the tick it was first reached
        self.curious_first = 0
        self.last_tick = 0

    def _walkable(self, terrain: Mapping[str, Any]) -> Set[Tile]:
        """The squares with at least one tile that has terrain; ``runs`` is (name index, length) pairs, row by row, -1 for none."""
        width, runs, at = terrain["width"], terrain["runs"], 0
        found: Set[Tile] = set()
        for code, length in zip(runs[::2], runs[1::2]):
            if code >= 0:
                found.update((tile % width // self.square_tiles, tile // width // self.square_tiles) for tile in range(at, at + length))
            at += length
        return found

    @staticmethod
    def _tile(position: Sequence[float]) -> Tile:
        return int(position[0]), int(position[1])

    def tick(self, tick: int, bodies: Iterable[Tuple[int, str, Optional[str], Optional[Sequence[float]]]]) -> None:
        """Add the living bodies of one tick."""
        self.last_tick = tick
        for eid, species, goal, position in sorted(bodies, key=lambda one: one[0]):
            if position is None:
                continue
            tile = self._tile(position)
            square = (tile[0] // self.square_tiles, tile[1] // self.square_tiles)
            body = self.bodies.get(eid)
            if body is None:
                self.bodies[eid] = _Body(species, square, tile)
                continue
            moved, body.at = tile != body.at, tile
            if tick < 1:
                continue
            if moved:
                for index in self.near.get(tile, ()):
                    self.reached.setdefault(index, tick)
            if square == body.start or square not in self.squares:
                continue
            body.visited.add(square)
            if square not in self.entered:
                self.entered[square] = tick
                self.curious_first += goal == self.curious_goal

    def _curve(self, first_ticks: Iterable[int]) -> List[List[int]]:
        found = list(first_ticks)
        return [[at, sum(1 for tick in found if tick <= at)] for at in self.curve_ticks if at <= self.last_tick]

    def summary(self) -> Dict[str, Any]:
        """The block the module docstring describes."""
        visited: Dict[str, Set[Tile]] = {}
        per_body: Dict[str, List[int]] = {}
        for body in self.bodies.values():
            visited.setdefault(body.species, set()).update(body.visited)
            per_body.setdefault(body.species, []).append(len(body.visited))
        kinds = {species: {"visited": len(visited[species]), "per_body": sorted(per_body[species])} for species in sorted(visited)}
        return {"square_tiles": self.square_tiles, "squares": len(self.squares), "visited": len(self.entered),
                "visited_at": self._curve(self.entered.values()), "curious_first": self.curious_first, "places": self.places,
                "reached_at": self._curve(self.reached.values()), "kinds": kinds}


def of_world(world: Any, square_tiles: int, curve_ticks: Sequence[int], curious_goal: str) -> Optional[ExploreSum]:
    """The sum for a header's ``world``; None when it cannot be read or holds no square, so the block is left out and the rest is kept."""
    try:
        found = ExploreSum(world, square_tiles, curve_ticks, curious_goal)
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        return None
    return found if found.squares else None

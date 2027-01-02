"""Which creatures stood on one tile for long during one run, summed from its review record. No ``src`` import.

``StandSum`` is fed once per living tick (tick 1 on) with every living body as ``(body id, species, goal name or None, fields)``, and ``hit`` with
the attacker and the victim of each fight mark, before the tick of the mark is fed. A stand is a run of ticks in which the body holds a goal that is
not one of rest, is not lodged and stays on one tile. A step, no goal, a rest goal, a bed, a hit given or taken, absence from a tick (death, gone)
and the end of the run close it. It is counted when it is longer than ``longer_than`` ticks, under the goal it held for most of it (on a tie the
goal held first). Summary: ``{"longer_than": n, "groups": [[goal, species, stands, mostly at night, lost health, longest, first tick, body], ...]}``,
sorted by goal and species; with ``needless`` (the species whose need profile has neither hunger nor sleep) also
``"without_needs"``, the stands of those. "Mostly at night" is more than half of the stand's ticks; "lost health" is health that fell between two ticks of it (never by
a blow, which closes the stand). ``first tick`` and ``body`` say where the longest is; of two equally
long ones the earlier first tick, then the lower body id.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import (
    Any,
    Callable,
    Collection,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Tuple,
)


@dataclass
class _Stand:
    species: str
    position: Tuple[int, int]
    first: int
    ticks: int = 0
    night: int = 0
    health: Optional[float] = None  # at the tick before
    lost: bool = False
    goals: Counter = field(default_factory=Counter)  # keeps the order in which the goals were first held


@dataclass
class _Group:
    stands: int = 0
    night: int = 0
    lost: int = 0
    best: Optional[Tuple[int, int, int]] = None  # (-ticks, first tick, body): the smallest is the longest


class StandSum:
    """The running sum over one record."""

    def __init__(self, longer_than: int, rest_goals: Collection[str], is_night: Callable[[int], bool],
                 needless: Optional[Collection[str]] = None) -> None:
        self.needless = None if needless is None else frozenset(needless)
        self.longer_than = longer_than
        self.rest_goals = frozenset(rest_goals)
        self.is_night = is_night
        self.open: Dict[int, _Stand] = {}
        self.groups: Dict[Tuple[str, str], _Group] = {}

    def tick(self, tick: int, bodies: Iterable[Tuple[int, str, Optional[str], Mapping[str, Any]]]) -> None:
        """Add one living tick."""
        standing = set()
        for eid, species, goal, fields in bodies:
            position = fields.get("position")
            if goal is None or goal in self.rest_goals or position is None or fields.get("lodged_in") is not None:
                continue
            standing.add(eid)
            tile = (position[0], position[1])
            stand = self.open.get(eid)
            if stand is None or stand.position != tile:
                self.hit(eid)
                stand = self.open[eid] = _Stand(species, tile, tick)
            stand.ticks += 1
            stand.night += self.is_night(tick)
            stand.goals[goal] += 1
            health = fields.get("hp")
            stand.lost |= health is not None and stand.health is not None and health < stand.health
            stand.health = health
        for eid in [eid for eid in self.open if eid not in standing]:
            self.hit(eid)

    def hit(self, eid: int) -> None:
        """Close the body's stand, if it has one."""
        stand = self.open.pop(eid, None)
        if stand is None or stand.ticks <= self.longer_than:
            return
        goal = max(stand.goals, key=stand.goals.__getitem__)
        group = self.groups.setdefault((goal, stand.species), _Group())
        group.stands += 1
        group.night += 2 * stand.night > stand.ticks
        group.lost += stand.lost
        found = (-stand.ticks, stand.first, eid)
        group.best = found if group.best is None else min(group.best, found)

    def summary(self) -> Dict[str, Any]:
        """The block the module docstring describes; closes what is open."""
        for eid in list(self.open):
            self.hit(eid)
        groups: List[List[Any]] = [[goal, species, group.stands, group.night, group.lost, -group.best[0], group.best[1], group.best[2]]
                                   for (goal, species), group in sorted(self.groups.items()) if group.best is not None]
        block = {"longer_than": self.longer_than, "groups": groups}
        if self.needless is not None:
            block["without_needs"] = sum(group[2] for group in groups if group[1] in self.needless)
        return block

"""What the land of a goal costs one body (Bible ch04): the share of the health it has left that the way there and the stay would take, on the recover bid's scale.

The rate is ``land_hazard.hazard_rate`` and nothing else. The body prices the land it stands on or sees on the straight way, and the land of the target itself, which it
perceives or remembers; land between that it does not see is not priced. Reads only: no state is written and no RNG drawn.
"""
from __future__ import annotations

from types import MappingProxyType
from typing import Any, Dict, Iterator, Mapping, NamedTuple, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.recover_settings import recover_settings
from src.content_semantics.land_hazard import HAZARD_SETTINGS_FILE, hazard_rate
from src.core.strategic import GoalKind
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.spatial_query import SpatialQueryService
from src.engine.walking_clock import own_pace

Tile = Tuple[int, int]
Position = Tuple[float, float]


class GoalLand(NamedTuple):
    """One goal kind's row: whether the price is taken off it, and the ticks it keeps a body at its target where its scorer sets none."""
    priced: bool
    stay_ticks: int


def goal_land_rows(catalog: Optional[Any] = None) -> Mapping[str, GoalLand]:
    """The rows of ``hazard_settings.yaml`` from ``catalog`` (default: the warmed catalog). Every ``GoalKind`` must be listed."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "hazard_settings", {}).get("hazard_settings")
    if record is None:
        raise ValueError(f"{HAZARD_SETTINGS_FILE}: no record with id 'hazard_settings'; the catalog did not load it or it failed its schema")
    listed, kinds = set(record.goals), {kind.value for kind in GoalKind}
    if listed != kinds:
        raise ValueError(f"{HAZARD_SETTINGS_FILE}: goals must list every goal kind once; missing {sorted(kinds - listed)}, unknown {sorted(listed - kinds)}")
    return MappingProxyType({kind: GoalLand(row.priced, row.stay_ticks) for kind, row in record.goals.items()})


def _straight_steps(here: Tile, there: Tile, limit: Optional[float]) -> Iterator[Tile]:
    """The tiles stepped onto along the straight way from ``here`` to ``there``, one of the four neighbours at a time, as far as ``limit`` tiles along either axis (None: the whole way)."""
    dx, dy = there[0] - here[0], there[1] - here[1]
    steps = abs(dx) + abs(dy)
    for i in range(1, steps + 1):
        across = (abs(dx) * i + steps // 2) // steps
        x = here[0] + (across if dx >= 0 else -across)
        y = here[1] + (i - across if dy >= 0 else across - i)
        if limit is not None and (abs(x - here[0]) > limit or abs(y - here[1]) > limit):
            return
        yield (x, y)


def land_cost(entity: Any, state: Any, target_pos: Optional[Position], stay_ticks: int) -> float:
    """The price of the land for a goal at ``target_pos`` that keeps ``entity`` there ``stay_ticks``: the recover bid's health weight times the share of the health left
    that the land would take, at most the whole weight. 0.0 for a goal without a place, and where no land on the way or at the target takes anything."""
    if target_pos is None:
        return 0.0
    lost = health_lost_on_way(entity, state, target_pos, stay_ticks, DEFAULT_RADIUS)
    if lost <= 0.0:
        return 0.0
    return recover_settings().health_weight * min(1.0, lost / max(1, entity.combat.hp))


def health_lost_on_way(entity: Any, state: Any, target_pos: Position, stay_ticks: int, limit: Optional[float]) -> float:
    """The health the land takes from ``entity`` on the straight way to ``target_pos`` (the first ``limit`` tiles of it; None: all of it) and in ``stay_ticks`` at the target."""
    rates: Dict[str, float] = {}

    def rate_at(tile: Tile) -> float:
        region = SpatialQueryService.get_region_at(state, tile)
        if region is None:
            return 0.0
        if region.id not in rates:
            rates[region.id] = hazard_rate(region, entity)
        return rates[region.id]

    here = (int(entity.navigation.position[0]), int(entity.navigation.position[1]))
    there = (int(target_pos[0]), int(target_pos[1]))
    walked = sum(rate_at(tile) for tile in _straight_steps(here, there, limit))
    return (walked * own_pace(entity) if walked else 0.0) + rate_at(there) * stay_ticks

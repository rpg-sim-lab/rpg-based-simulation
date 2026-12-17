"""A camp is not foodless by construction (owner decision D57).

A camp's spawns are placed at the camp position. No spawn keeps to a range of it (divergence 2.276), and a camp with no food
node near it still leaves its spawns to start far from any way to eat. ``camp_food_gaps`` names those camps; the corpus test holds
every composed world to it.
"""
from __future__ import annotations

from typing import Callable, Dict, List

from src.core.items import food_hunger_recovery
from src.core.region_resolution import resolve_region_among
from src.core.state import AuthoritativeState, CampState

# How near a camp a food node must be to count as the camp's own food.
CAMP_FOOD_RADIUS = 8.0

# Whether a kind (species id) can eat an item (item id). The diet rule lives in the engine (``appraisal.kind_can_eat_item``), a layer this content-pipeline
# module must not import, so the caller passes it; the default counts any food, as before the diet gate.
Eats = Callable[[str, str], bool]
_EATS_ANYTHING: Eats = lambda kind, item: True  # noqa: E731


def camp_food_gaps(state: AuthoritativeState, eats: Eats = _EATS_ANYTHING) -> List[str]:
    """Ids of the camps that have no food node with charges within ``CAMP_FOOD_RADIUS`` of them, food their own kind can eat (``eats``)."""
    return sorted(camp_id for camp_id, camp in state.camps.items() if not _food_in_range(state, camp, eats))


def _food_in_range(state: AuthoritativeState, camp: CampState, eats: Eats) -> List:
    """The nodes with charges near the camp whose food the camp's own kind can eat (a diet that cannot eat a food has no way from it)."""
    cx, cy = camp.position
    return [n for n in state.resource_nodes.values()
            if n.remaining_charges > 0 and food_hunger_recovery(n.yields_item) > 0.0 and eats(camp.kind, n.yields_item)
            and abs(n.position[0] - cx) + abs(n.position[1] - cy) <= CAMP_FOOD_RADIUS]


def camp_food_sources(state: AuthoritativeState, eats: Eats = _EATS_ANYTHING) -> Dict[str, str]:
    """For each camp with a food way near, the id of the region (the land) that supplies the nearest one.

    The designer's rule: a camp's food is its own land's wild food, the amount from that land's fertility. This names the land, so a
    report can say which region supplied the way."""
    sources: Dict[str, str] = {}
    for camp_id, camp in state.camps.items():
        cx, cy = camp.position
        in_range = _food_in_range(state, camp, eats)
        if not in_range:
            continue
        nearest = min(in_range, key=lambda n: (abs(n.position[0] - cx) + abs(n.position[1] - cy), n.id))
        region = resolve_region_among(state.regions.values(), nearest.position[0], nearest.position[1])
        sources[camp_id] = region.id if region is not None else "unowned"
    return sources

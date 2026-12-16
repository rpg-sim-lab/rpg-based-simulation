"""
src/engine/lead_search.py
───────────────────────────────────────────────────────────────────────────────
M1 item 4 S3 (KNOW-05; rpg-designer Q2 = A): what a subject does with a lead that names only a region. Outside the region it walks to the
region's centre (the nearest passable tile inside it); inside, it looks, for at most ``lead_search_ticks``. A look that finds nothing marks
(subject material, region) searched, and the lead is not taken up again until ``lead_search_recheck_ticks`` have passed. A node becomes a
destination only once the subject itself knows it (F2).

``with_area_searches`` is the writer, called by the known-places phase: it keeps the typed ``AreaSearch`` records. The pure reader of these
records, ``material_destination``, is in ``src.ai.goals.told_area``. No RNG in either.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Dict, Iterator, Optional, Tuple

from src.core.cognition import (
    CLASS_NODE,
    AreaSearch,
    SpatialMemory,
    area_search_key,
    known_places_of,
)
from src.core.strategic import LeadCertainty
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService

Position = Tuple[float, float]


def known_node_of(state: Any, subject: Any, material: str) -> Optional[Position]:
    """The nearest node the SUBJECT remembers, harvestable as last seen, that yields ``material``. A node's item is static, so it is read by id."""
    def yields_it(place: Any) -> bool:
        node = state.resource_nodes.get(int(place.place_id.split(":", 1)[1]))
        return bool(place.seen_state.open and node is not None and node.yields_item == material)

    places = known_places_of(subject, CLASS_NODE, accept=yields_it)
    if not places:
        return None
    ox, oy = subject.navigation.position
    return min(places, key=lambda p: (abs(p.position[0] - ox) + abs(p.position[1] - oy), p.place_id)).position


def is_inside(state: Any, position: Position, region_id: str) -> bool:
    """True when ``position`` belongs to the region (region precedence decides where regions overlap)."""
    region = SpatialQueryService.get_region_at(state, position)
    return region is not None and region.id == region_id


def region_walk_target(state: Any, region_id: str) -> Optional[Position]:
    """The nearest tile to the region's centre that lies in the region and has no static obstruction (terrain, building, world edge), or None."""
    region = state.regions.get(region_id)
    if region is None:
        return None
    x_min, y_min, x_max, y_max = (int(v) for v in region.bounds)
    cx, cy = region.center
    best: Optional[Tuple[float, int, int]] = None
    radius, limit = 0, max(x_max - x_min, y_max - y_min) + 1
    # Square rings outward from the centre, stopped once no farther ring can hold a nearer tile: a large region is not read whole.
    while radius <= limit and (best is None or (radius - 1) ** 2 <= best[0]):
        for x, y in _ring(int(cx), int(cy), radius):
            found = ((x - cx) ** 2 + (y - cy) ** 2, y, x)
            if (best is None or found < best) and _walkable_in(state, x, y, region_id):
                best = found
        radius += 1
    return None if best is None else (float(best[2]), float(best[1]))


def _walkable_in(state: Any, x: int, y: int, region_id: str) -> bool:
    position = (float(x), float(y))
    return is_inside(state, position, region_id) and LegalityServiceV2.is_statically_open(position, state)


def _ring(ox: int, oy: int, radius: int) -> Iterator[Tuple[int, int]]:
    """The tiles at Chebyshev distance ``radius`` from (ox, oy)."""
    if radius == 0:
        yield ox, oy
        return
    for x in range(ox - radius, ox + radius + 1):
        yield x, oy - radius
        yield x, oy + radius
    for y in range(oy - radius + 1, oy + radius):
        yield ox - radius, y
        yield ox + radius, y


def _wanted_searches(entity: Any) -> Dict[str, Tuple[str, str]]:
    """``key -> (material, region)`` for each region lead that answers an unresolved material blocker."""
    materials = {b.subject for b in entity.strategic.blockers.values() if b.kind == "material" and not b.resolved}
    if not materials:
        return {}
    return {area_search_key(l.subject, l.area_region_id): (l.subject, l.area_region_id) for l in entity.strategic.leads.values()
            if l.kind == "location" and l.area_region_id is not None and l.certainty != LeadCertainty.EXHAUSTED and l.subject in materials}


def _carried_over(state: Any, holder: Any, record: AreaSearch, wanted: bool, settings: Any) -> Optional[AreaSearch]:
    """What becomes of one record this tick: a standing mark stays and an expired one goes; a walk or look ends when the region is no longer
    wanted or a node is now known; the look's clock starts on arrival, or after ``lead_search_ticks`` of not arriving; and a look that has run
    ``lead_search_ticks`` turns into the searched mark."""
    tick = int(state.tick)
    if record.expires_tick is not None:
        return record if record.searched(tick) else None
    if not wanted or known_node_of(state, holder, record.material) is not None:
        return None
    if record.started_tick is None:
        if _arrived(state, holder, record.region_id) or tick - record.taken_tick >= settings.lead_search_ticks:
            return replace(record, started_tick=tick)
        return record
    if tick - record.started_tick < settings.lead_search_ticks:
        return record
    return replace(record, expires_tick=tick + settings.lead_search_recheck_ticks)


def _arrived(state: Any, holder: Any, region_id: str) -> bool:
    """True when the subject stands within one tile of the walk target."""
    target = region_walk_target(state, region_id)
    px, py = holder.navigation.position
    return target is not None and abs(px - target[0]) + abs(py - target[1]) <= 1.0


def with_area_searches(state: Any, entity: Any, spatial: SpatialMemory, cognition: Any, settings: Any) -> SpatialMemory:
    """``spatial`` with the subject's area searches brought up to this tick; the same ``spatial`` when nothing changes. A record is opened for
    a wanted region (an expired mark allows that again at once): inside it the look starts at once, outside it after the walk."""
    wanted = _wanted_searches(entity)
    if not wanted and not spatial.area_searches:
        return spatial
    holder = SimpleNamespace(cognition=replace(cognition, memory=replace(cognition.memory, spatial=spatial)), navigation=entity.navigation)
    records: Dict[str, AreaSearch] = {}
    for key, record in spatial.area_searches.items():
        kept = _carried_over(state, holder, record, key in wanted, settings)
        if kept is not None:
            records[key] = kept
    tick = int(state.tick)
    for key, (material, region_id) in sorted(wanted.items()):
        if key not in records and known_node_of(state, holder, material) is None:
            inside = is_inside(state, entity.navigation.position, region_id)
            records[key] = AreaSearch(material=material, region_id=region_id, taken_tick=tick, started_tick=tick if inside else None)
    if records == dict(spatial.area_searches):
        return spatial
    return replace(spatial, area_searches=records)

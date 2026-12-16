"""
src/engine/lead_search.py
───────────────────────────────────────────────────────────────────────────────
M1 item 4 S3 (KNOW-05; rpg-designer Q2 = A): what a subject does with a lead that names only a region. Outside the region it walks to the
region's centre (the nearest passable tile inside it); inside, it looks, for at most ``lead_search_ticks``. A look that finds nothing marks
(subject material, region) searched, and the lead is not taken up again until ``lead_search_recheck_ticks`` have passed. A node becomes a
destination only once the subject itself knows it (F2).

Two halves. ``with_area_searches`` is the writer, called by the known-places phase: it keeps the typed ``AreaSearch`` records. The readers
(``material_destination``) are pure: they read the state and the record and write nothing. No RNG in either.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Dict, Iterator, Optional, Tuple

from src.core.cognition import CLASS_NODE, AreaSearch, SpatialMemory, area_search_key, known_places_of
from src.core.strategic import LeadCertainty, LeadState
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService

Position = Tuple[float, float]


def _known_node_of(state: Any, subject: Any, material: str) -> Optional[Position]:
    """The nearest node the SUBJECT remembers, harvestable as last seen, that yields ``material``. A node's item is static, so it is read by id."""
    def yields_it(place: Any) -> bool:
        node = state.resource_nodes.get(int(place.place_id.split(":", 1)[1]))
        return bool(place.seen_state.open and node is not None and node.yields_item == material)

    places = known_places_of(subject, CLASS_NODE, accept=yields_it)
    if not places:
        return None
    ox, oy = subject.navigation.position
    return min(places, key=lambda p: (abs(p.position[0] - ox) + abs(p.position[1] - oy), p.place_id)).position


def _inside(state: Any, position: Position, region_id: str) -> bool:
    region = SpatialQueryService.get_region_at(state, position)
    return region is not None and region.id == region_id


def region_walk_target(state: Any, region_id: str) -> Optional[Position]:
    """The nearest tile to the region's centre that lies in the region and has no static obstruction (terrain, building, world edge), or None."""
    region = state.regions.get(region_id)
    if region is None:
        return None
    x_min, y_min, x_max, y_max = (int(v) for v in region.bounds)
    cx, cy = region.center
    ox, oy = int(cx), int(cy)
    best: Optional[Tuple[float, int, int]] = None
    radius, limit = 0, max(x_max - x_min, y_max - y_min) + 1
    # Square rings outward from the centre, stopped once no farther ring can hold a nearer tile: a large region is not read whole.
    while radius <= limit and (best is None or (radius - 1) ** 2 <= best[0]):
        for x, y in _ring(ox, oy, radius):
            if not (x_min <= x <= x_max and y_min <= y <= y_max):
                continue
            found = ((x - cx) ** 2 + (y - cy) ** 2, y, x)
            if (best is None or found < best) and _inside(state, (float(x), float(y)), region_id) and LegalityServiceV2.is_statically_open((float(x), float(y)), state):
                best = found
        radius += 1
    return None if best is None else (float(best[2]), float(best[1]))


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


def _open_material_leads(entity: Any, material: str, tick: int) -> Tuple[LeadState, ...]:
    """The location leads for ``material`` that may be taken up now: a region lead that is exhausted, or whose region was searched and not yet due again, is left out."""
    searches = entity.cognition.memory.spatial.area_searches
    out = []
    for lead in entity.strategic.leads.values():
        if lead.subject != material or lead.kind != "location":
            continue
        if lead.area_region_id is not None:
            record = searches.get(area_search_key(material, lead.area_region_id))
            if lead.certainty == LeadCertainty.EXHAUSTED or (record is not None and record.searched(tick)):
                continue
        out.append(lead)
    return tuple(out)


def material_destination(state: Any, entity: Any, material: str) -> Optional[Position]:
    """Where a subject blocked on ``material`` goes on what it has been told, or None. A lead with a coordinate gives it (as before S3). A
    region lead gives a node the subject now knows; else, outside the region, the walk target; else (inside, looking) the subject's own
    position."""
    leads = _open_material_leads(entity, material, state.tick)
    if not leads:
        return None
    lead = leads[0]
    if lead.area_region_id is None:
        try:
            x, y = (float(v) for v in lead.detail.split(","))
        except (ValueError, AttributeError):
            return None
        return (x, y)
    node = _known_node_of(state, entity, material)
    if node is not None:
        return node
    if _inside(state, entity.navigation.position, lead.area_region_id):
        return (float(entity.navigation.position[0]), float(entity.navigation.position[1]))
    return region_walk_target(state, lead.area_region_id)


def _wanted_searches(entity: Any) -> Dict[str, Tuple[str, str]]:
    """``key -> (material, region)`` for each region lead that answers an unresolved material blocker."""
    materials = {b.subject for b in entity.strategic.blockers.values() if b.kind == "material" and not b.resolved}
    if not materials:
        return {}
    return {area_search_key(l.subject, l.area_region_id): (l.subject, l.area_region_id) for l in entity.strategic.leads.values()
            if l.kind == "location" and l.area_region_id is not None and l.certainty != LeadCertainty.EXHAUSTED and l.subject in materials}


def with_area_searches(state: Any, entity: Any, spatial: SpatialMemory, cognition: Any, settings: Any) -> SpatialMemory:
    """``spatial`` with the subject's area searches brought up to this tick; the same ``spatial`` when nothing changes. A record starts when
    the subject is inside a wanted region; ends when it knows such a node or no longer wants the region; turns into the searched mark after
    ``lead_search_ticks``; and a mark is removed once it expires."""
    tick = int(state.tick)
    wanted = _wanted_searches(entity)
    if not wanted and not spatial.area_searches:
        return spatial
    holder = SimpleNamespace(cognition=replace(cognition, memory=replace(cognition.memory, spatial=spatial)), navigation=entity.navigation)
    records: Dict[str, AreaSearch] = {}
    for key, record in spatial.area_searches.items():
        if record.expires_tick is not None:
            if record.searched(tick):
                records[key] = record
        elif key in wanted and _known_node_of(state, holder, record.material) is None:
            records[key] = record if tick - record.started_tick < settings.lead_search_ticks else replace(record, expires_tick=tick + settings.lead_search_recheck_ticks)
    for key, (material, region_id) in sorted(wanted.items()):
        if key not in spatial.area_searches and _known_node_of(state, holder, material) is None and _inside(state, entity.navigation.position, region_id):
            records[key] = AreaSearch(material=material, region_id=region_id, started_tick=tick)
    if records == dict(spatial.area_searches):
        return spatial
    return replace(spatial, area_searches=records)

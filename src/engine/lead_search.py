"""
src/engine/lead_search.py
───────────────────────────────────────────────────────────────────────────────
M1 item 4 S3 (KNOW-05; rpg-designer Q2 = A): what a subject does with a lead that names only a region. Outside the region it walks to the
region's centre (the nearest passable tile inside it); inside, it looks cell by cell. The record counts only the ticks the subject is inside the
region and headed where this search says; ``lead_search_ticks`` of them mark (subject material, region) searched. A region that is the
destination for ``lead_search_give_up_ticks`` without reaching that count is given up: not searched, and the next told region opens. Either way
the lead is not taken up again until ``lead_search_recheck_ticks`` have passed. A node becomes a destination only once the subject knows it (F2).

``selected_lead`` is the one reader of where a material leads (``src.ai.goals.told_area`` serves it to the decisions).
``with_area_searches`` is the writer, called by the known-places phase: it keeps the typed ``AreaSearch`` records. No RNG in either.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Dict, Iterator, Optional, Tuple

from src.content.perception_settings import PerceptionSettings, perception_settings
from src.core.cognition import (
    CLASS_NODE,
    AreaSearch,
    SpatialMemory,
    area_search_key,
    known_places_of,
)
from src.core.strategic import LeadCertainty, LeadState
from src.engine.legality import LegalityServiceV2
from src.engine.search_cells import next_cell_in_region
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


def destination_for(state: Any, entity: Any, region_id: str, settings: Optional[PerceptionSettings] = None) -> Optional[Position]:
    """Where the search of ``region_id`` sends the subject now: outside it, the walk target; inside, the nearest cell of the region it has not
    swept, or its own tile when every cell is swept."""
    here = (float(entity.navigation.position[0]), float(entity.navigation.position[1]))
    if not is_inside(state, here, region_id):
        return region_walk_target(state, region_id)
    cell = next_cell_in_region(state, entity, settings or perception_settings(), region_id)
    return cell if cell is not None else here


def _taken_up(entity: Any, lead: LeadState, tick: int) -> bool:
    """False for a region lead that is exhausted, or whose record is closed (searched or given up) and not yet due again."""
    if lead.area_region_id is None:
        return True
    record = entity.cognition.memory.spatial.area_searches.get(area_search_key(lead.subject, lead.area_region_id))
    return lead.certainty != LeadCertainty.EXHAUSTED and not (record is not None and record.closed(tick))


def _held_region(entity: Any, material: str) -> Optional[str]:
    """The region that holds the selection for ``material``: that of its open record being sought, or None."""
    return next((r.region_id for r in entity.cognition.memory.spatial.area_searches.values()
                 if r.material == material and r.sought_tick is not None and r.expires_tick is None), None)


def _destination_of(state: Any, entity: Any, lead: LeadState, material: str) -> Optional[Position]:
    """The place ``lead`` names, or None: its coordinate; for a region lead, a node the subject now knows, else its search destination."""
    if lead.area_region_id is None:
        try:
            x, y = (float(v) for v in lead.detail.split(","))
        except (ValueError, AttributeError):
            return None
        return (x, y)
    known = known_node_of(state, entity, material)
    return known if known is not None else destination_for(state, entity, lead.area_region_id)


def _places(state: Any, entity: Any, material: str) -> Iterator[Tuple[LeadState, Position]]:
    """In lead order, each location lead for ``material`` that may be taken up and names a place, with the destination it gives."""
    for lead in entity.strategic.leads.values():
        if lead.subject == material and lead.kind == "location" and _taken_up(entity, lead, state.tick):
            destination = _destination_of(state, entity, lead, material)
            if destination is not None:
                yield lead, destination


def selected_lead(state: Any, entity: Any, material: str) -> Optional[Tuple[LeadState, Position]]:
    """The lead that places ``material`` now, with its destination, or None: the first in lead order, except that a region being sought keeps the
    selection over every other region until it is searched or given up. A lead naming no place (no coordinate, no region) hides none."""
    picks = _places(state, entity, material)
    first = next(picks, None)
    if first is None or first[0].area_region_id is None:
        return first
    held = _held_region(entity, material)
    if held is None or first[0].area_region_id == held:
        return first
    return next((pick for pick in picks if pick[0].area_region_id == held), first)


def _wanted_searches(entity: Any) -> Dict[str, Tuple[str, str]]:
    """``key -> (material, region)`` for each region lead that answers an unresolved material blocker."""
    materials = {b.subject for b in entity.strategic.blockers.values() if b.kind == "material" and not b.resolved}
    if not materials:
        return {}
    return {area_search_key(l.subject, l.area_region_id): (l.subject, l.area_region_id) for l in entity.strategic.leads.values()
            if l.kind == "location" and l.area_region_id is not None and l.certainty != LeadCertainty.EXHAUSTED and l.subject in materials}


def _carried_over(state: Any, holder: Any, record: AreaSearch, wanted: bool) -> Optional[AreaSearch]:
    """Whether a record lives on: a closed one stays until it expires; an open one ends when the region is no longer wanted or a node is known."""
    if record.expires_tick is not None:
        return record if record.closed(int(state.tick)) else None
    if not wanted or known_node_of(state, holder, record.material) is not None:
        return None
    return record


def _on_search(state: Any, entity: Any, region_id: str, settings: PerceptionSettings) -> bool:
    """True when the subject is inside the region and its navigation target is where this search sends it (read from the memory it chose by)."""
    target = entity.navigation.target
    return (target is not None and is_inside(state, entity.navigation.position, region_id)
            and (float(target[0]), float(target[1])) == destination_for(state, entity, region_id, settings))


def _advanced(state: Any, entity: Any, record: AreaSearch, settings: PerceptionSettings) -> AreaSearch:
    """The SELECTED record after this tick: its give-up clock started, the tick counted when the subject was on the search, and the record closed
    as searched at ``lead_search_ticks`` counted ticks, else as given up ``lead_search_give_up_ticks`` after it was last selected."""
    tick = int(state.tick)
    sought = tick if record.sought_tick is None else record.sought_tick
    record = replace(record, sought_tick=sought)
    if _on_search(state, entity, record.region_id, settings):
        started = record.started_tick if record.started_tick is not None else tick
        record = replace(record, counted_ticks=record.counted_ticks + 1, started_tick=started)
    if record.counted_ticks >= settings.lead_search_ticks:
        return replace(record, expires_tick=tick + settings.lead_search_recheck_ticks)
    if tick - sought >= settings.lead_search_give_up_ticks:
        return replace(record, expires_tick=tick + settings.lead_search_recheck_ticks, gave_up_tick=tick)
    return record


def _selected_key(state: Any, holder: Any) -> Optional[str]:
    """The record key of the region the subject is headed to: that of the lead selected for its first unresolved material blocker."""
    material = next((b.subject for b in holder.strategic.blockers.values() if b.kind == "material" and not b.resolved), None)
    if material is None or known_node_of(state, holder, material) is not None:
        return None
    picked = selected_lead(state, holder, material)
    if picked is None or picked[0].area_region_id is None:
        return None
    return area_search_key(material, picked[0].area_region_id)


def _time_selected(state: Any, entity: Any, records: Dict[str, AreaSearch], selected: Optional[str], settings: Any) -> None:
    """Advance the selected record in ``records``; an open one no longer selected loses ``sought_tick``, so its give-up budget starts again
    when it is selected again."""
    for key, record in records.items():
        if key != selected and record.expires_tick is None and record.sought_tick is not None:
            records[key] = replace(record, sought_tick=None)
    if selected in records:
        records[selected] = _advanced(state, entity, records[selected], settings)


def with_area_searches(state: Any, entity: Any, spatial: SpatialMemory, cognition: Any, settings: Any) -> SpatialMemory:
    """``spatial`` with the subject's area searches brought up to this tick; the same ``spatial`` when nothing changes. A record is opened for
    every wanted region (an expired one allows that again at once); only the selected one is timed and counted, and ``sought_tick`` is the tick it
    last became selected."""
    wanted = _wanted_searches(entity)
    if not wanted and not spatial.area_searches:
        return spatial

    def holding(memory_spatial: SpatialMemory) -> Any:
        return SimpleNamespace(cognition=replace(cognition, memory=replace(cognition.memory, spatial=memory_spatial)),
                               navigation=entity.navigation, strategic=entity.strategic)

    holder = holding(spatial)
    records: Dict[str, AreaSearch] = {}
    for key, record in spatial.area_searches.items():
        kept = _carried_over(state, holder, record, key in wanted)
        if kept is not None:
            records[key] = kept
    tick = int(state.tick)
    for key, (material, region_id) in sorted(wanted.items()):
        if key not in records and known_node_of(state, holder, material) is None:
            records[key] = AreaSearch(material=material, region_id=region_id, taken_tick=tick)
    selected = _selected_key(state, holding(replace(spatial, area_searches=records)))
    _time_selected(state, entity, records, selected, settings)
    if records == dict(spatial.area_searches):
        return spatial
    return replace(spatial, area_searches=records)

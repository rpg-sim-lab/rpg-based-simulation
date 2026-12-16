"""
src/ai/goals/told_area.py
───────────────────────────────────────────────────────────────────────────────
M1 item 4 S3 (KNOW-05): where a subject blocked on a material goes on what it has been told. A pure read of the state and of the typed
``AreaSearch`` records that ``src.engine.lead_search`` keeps; it writes nothing and draws no RNG.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

from src.content.perception_settings import perception_settings
from src.core.cognition import area_search_key
from src.core.strategic import LeadCertainty, LeadState
from src.engine.lead_search import is_inside, known_node_of, region_walk_target
from src.engine.search_cells import next_cell_in_region

Position = Tuple[float, float]


def _taken_up(entity: Any, lead: LeadState, tick: int) -> bool:
    """False for a region lead that is exhausted, or whose region was searched and is not yet due again."""
    if lead.area_region_id is None:
        return True
    record = entity.cognition.memory.spatial.area_searches.get(area_search_key(lead.subject, lead.area_region_id))
    return lead.certainty != LeadCertainty.EXHAUSTED and not (record is not None and record.searched(tick))


def _destination_of(state: Any, entity: Any, lead: LeadState) -> Optional[Position]:
    """A coordinate lead gives its tile. A region lead gives a node the subject now knows; else the walk target while it is still on its way
    (or, outside with no record yet, about to be); else, looking, the nearest cell of the region it has not swept."""
    if lead.area_region_id is None:
        try:
            x, y = (float(v) for v in lead.detail.split(","))
        except (ValueError, AttributeError):
            return None
        return (x, y)
    node = known_node_of(state, entity, lead.subject)
    if node is not None:
        return node
    return _look_or_walk(state, entity, lead.subject, lead.area_region_id)


def _look_or_walk(state: Any, entity: Any, material: str, region_id: str) -> Optional[Position]:
    record = entity.cognition.memory.spatial.area_searches.get(area_search_key(material, region_id))
    here = (float(entity.navigation.position[0]), float(entity.navigation.position[1]))
    looking = record.looking() if record is not None else is_inside(state, here, region_id)
    if not looking:
        return region_walk_target(state, region_id)
    cell = next_cell_in_region(state, entity, perception_settings(), region_id)
    return cell if cell is not None else here


def material_destination(state: Any, entity: Any, material: str) -> Optional[Position]:
    """The destination of the first location lead for ``material`` that may be taken up and names a place, or None. A lead naming no place
    (no coordinate, no region) does not hide a later one."""
    for lead in entity.strategic.leads.values():
        if lead.subject == material and lead.kind == "location" and _taken_up(entity, lead, state.tick):
            destination = _destination_of(state, entity, lead)
            if destination is not None:
                return destination
    return None

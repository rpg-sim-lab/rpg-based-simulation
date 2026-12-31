"""Which one thing on a tile a body is offered: the first it can take."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.engine.carcass import lootable_corpse
from src.engine.interaction import InteractionSystem
from src.engine.spatial_query import SpatialQueryService

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, CorpseState, EntityState


def first_takeable(state: AuthoritativeState, entity: EntityState, pos: tuple[float, float]) -> Optional[int]:
    """The id of the first thing at ``pos`` this body can take: the node, then the ground items in their offered order, then the corpses;
    None when it can take nothing there."""
    def takes(target_id: int) -> bool:
        return InteractionSystem.can_take(state, entity, target_id)

    node = SpatialQueryService.get_node_at(state, pos)
    if node is not None and takes(node.id):
        return node.id
    for item in SpatialQueryService.get_ground_items_at(state, pos):
        if takes(item.id):
            return item.id
    mapped: Optional[CorpseState] = SpatialQueryService.get_corpse_at(state, pos)
    if mapped is None:
        return None
    corpse = lootable_corpse(entity, state, mapped, takes=lambda c: takes(c.id))
    return corpse.id if corpse else None

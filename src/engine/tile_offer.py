"""Which one thing on a tile a body is offered: the first it can take."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.engine.carcass import lootable_corpse
from src.engine.interaction import InteractionSystem
from src.engine.spatial_query import SpatialQueryService

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, CorpseState, EntityState


def held_on_tile(state: AuthoritativeState, entity: EntityState, pos: tuple[float, float]) -> Optional[int]:
    """The id the body is already channelling on, when that thing is still at ``pos``; else None."""
    held = entity.interaction.target_node_id
    if held is None:
        return None
    node = SpatialQueryService.get_node_at(state, pos)
    if node is not None and node.id == held:
        return held
    if any(g.id == held for g in SpatialQueryService.get_ground_items_at(state, pos)):
        return held
    corpse = state.corpses.get(held)
    return held if corpse is not None and corpse.position == pos else None


def first_takeable(state: AuthoritativeState, entity: EntityState, pos: tuple[float, float]) -> Optional[int]:
    """The id of the first thing at ``pos`` this body can take: the thing it is already channelling on, else the node, then the ground items in their
    offered order, then the corpses; None when it can take nothing there."""
    def takes(target_id: int) -> bool:
        return InteractionSystem.can_take(state, entity, target_id)

    held = held_on_tile(state, entity, pos)
    if held is not None and takes(held):
        return held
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

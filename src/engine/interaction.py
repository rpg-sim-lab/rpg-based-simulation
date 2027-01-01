# Compliance IDs: TOWN-005, TOWN-010, TOWN-020
"""What a body can take from a thing, and how content it may not take is counted. The taking itself is an action (`pipeline_phases.body_actions`)."""
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING, List, Optional

from src.core.enums import ReasonCode
from src.core.inventory import InventoryService
from src.core.updates import RejectionEvent
from src.engine.appraisal import can_gather_item
from src.engine.carcass import corpse_offer, corpse_take


if TYPE_CHECKING:
    from src.core.models.world_records import CorpseState, GroundItemState
    from src.core.state import AuthoritativeState, EntityState, ItemStack, ResourceNodeState
    from src.core.updates import StateUpdate


# Key in `rejections_delta` / `AuthoritativeState.rejection_registry` counting interactions
# rejected because the target would yield an item id `ItemRegistry` does not know.
UNKNOWN_ITEM_REJECTION_KEY = "INTERACTION_UNKNOWN_ITEM"
# The same, for an interaction with a node whose item the body may not gather.
CANNOT_GATHER_REJECTION_KEY = "INTERACTION_CANNOT_GATHER"


def note_unknown_item(update: StateUpdate, tick: int, actor_id: int, target_id: int) -> StateUpdate:
    """`update` with one unknown-item rejection (counter and typed event): a content defect, loud without being fatal."""
    return replace(
        update,
        rejections_delta={**update.rejections_delta, UNKNOWN_ITEM_REJECTION_KEY: update.rejections_delta.get(UNKNOWN_ITEM_REJECTION_KEY, 0) + 1},
        rejection_events=[*update.rejection_events, RejectionEvent(tick=tick, actor_id=actor_id, action_kind="interact", reason=ReasonCode.UNKNOWN_ITEM, target_id=target_id)],
    )


def note_unknown_corpse_item(update: StateUpdate, state: AuthoritativeState, entity: EntityState, corpse: CorpseState) -> StateUpdate:
    """`update` with an unknown-item rejection when `corpse` holds an id no content knows. A corpse offer leaves such a stack out, so it is named here, once:
    on the tick the body is done with the corpse, when it loots or is offered nothing."""
    if not InventoryService.unknown_item_ids(corpse_take(entity, state, corpse).items):
        return update
    return note_unknown_item(update, state.tick, entity.id, corpse.id)


def _proposed_items(state: AuthoritativeState, entity: EntityState, node: Optional[ResourceNodeState], ground_item: Optional[GroundItemState],
                    corpse: Optional[CorpseState]) -> Optional[List[ItemStack]]:
    """What taking from a node, ground item or corpse would add to the inventory; None when the corpse holds nothing for this looter."""
    from src.core.state import ItemStack

    if node:
        return [ItemStack(node.yields_item, 1)]
    if ground_item:
        return ground_item.stack()  # a coin purse holds no item
    if corpse is None:
        return []
    return corpse_offer(entity, state, corpse)


def _offered_items(state: AuthoritativeState, entity: EntityState, node: Optional[ResourceNodeState], ground_item: Optional[GroundItemState],
                   corpse: Optional[CorpseState]) -> Optional[List[ItemStack]]:
    """As `_proposed_items`, and None for a node with no charge left or whose item the body may not gather."""
    if node and (node.remaining_charges <= 0 or not can_gather_item(entity, node.yields_item)):
        return None
    return _proposed_items(state, entity, node, ground_item, corpse)


def can_take(state: AuthoritativeState, entity: EntityState, target_id: int) -> bool:
    """Whether this body may take from the node, ground item or corpse ``target_id``. A pure read: it counts and traces nothing."""
    node = state.resource_nodes.get(target_id)
    ground_item = state.ground_items.get(target_id) if not node else None
    corpse = state.corpses.get(target_id) if not node and not ground_item else None
    if not node and not ground_item and not corpse:
        return False
    offered = _offered_items(state, entity, node, ground_item, corpse)
    return offered is not None and InventoryService.can_add_items(entity.inventory, offered)

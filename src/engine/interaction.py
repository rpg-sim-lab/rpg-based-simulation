# Compliance IDs: TOWN-005, TOWN-010, TOWN-020
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING, Dict, List, Optional

from src.core.enums import ReasonCode
from src.core.inventory import InventoryService
from src.core.updates import InteractionUpdate, RejectionEvent, ResourceNodeUpdate, IdentityUpdate
from src.engine.appraisal import can_gather_item
from src.engine.carcass import corpse_offer, corpse_take
from src.engine.killed_this_tick import killed_this_tick


if TYPE_CHECKING:
    from src.core.models.world_records import CorpseState, GroundItemState
    from src.core.state import AuthoritativeState, EntityState, ItemStack, ResourceNodeState
    from src.core.updates import StateUpdate, EntityUpdate


# Key in `rejections_delta` / `AuthoritativeState.rejection_registry` counting interactions
# rejected because the target would yield an item id `ItemRegistry` does not know.
UNKNOWN_ITEM_REJECTION_KEY = "INTERACTION_UNKNOWN_ITEM"
# The same, for an interaction with a node whose item the body may not gather.
CANNOT_GATHER_REJECTION_KEY = "INTERACTION_CANNOT_GATHER"


def _interrupted(entity: EntityState, ent_upd: EntityUpdate) -> bool:
    """True when this tick breaks the body's interaction off: it moved, it turned to another target, or it took significant damage (Law 159)."""
    held = entity.interaction.target_node_id
    proposed = ent_upd.interaction.target_node_id if ent_upd.interaction else None
    if ent_upd.moved_this_tick or (proposed is not None and held is not None and proposed != held):
        return True
    damage = ent_upd.combat.damage_taken if ent_upd.combat else 0
    max_hp = entity.combat.max_hp if entity.combat else 100
    return damage > 0 and (damage > max_hp * 0.05 or damage >= 10)


def _note_unknown_item(update: StateUpdate, tick: int, actor_id: int, target_id: int) -> StateUpdate:
    """`update` with one unknown-item rejection (counter and typed event): a content defect, loud without being fatal."""
    return replace(
        update,
        rejections_delta={**update.rejections_delta, UNKNOWN_ITEM_REJECTION_KEY: update.rejections_delta.get(UNKNOWN_ITEM_REJECTION_KEY, 0) + 1},
        rejection_events=[*update.rejection_events, RejectionEvent(tick=tick, actor_id=actor_id, action_kind="interact", reason=ReasonCode.UNKNOWN_ITEM, target_id=target_id)],
    )


def _note_cannot_gather(update: StateUpdate, entity: EntityState, node: Optional[ResourceNodeState]) -> StateUpdate:
    """`update` with a cannot-gather rejection counted when `node` yields what this body may not gather."""
    if node is None or can_gather_item(entity, node.yields_item):
        return update
    return replace(update, rejections_delta={**update.rejections_delta, CANNOT_GATHER_REJECTION_KEY: update.rejections_delta.get(CANNOT_GATHER_REJECTION_KEY, 0) + 1})


def _settles(ent_upd: EntityUpdate, offered: Optional[List[ItemStack]], finished: bool) -> bool:
    """Whether the channel settles this tick: the body is offered nothing, or it `finished` with no transfer of its own waiting."""
    return offered is None or (finished and not ent_upd.resource_transfers)


def _note_unknown_corpse_item(update: StateUpdate, state: AuthoritativeState, entity: EntityState, corpse: Optional[CorpseState], settles: bool) -> StateUpdate:
    """`update` with an unknown-item rejection when `corpse` holds an id no content knows. A corpse offer leaves such a stack out, so it is named here, once:
    on the tick the channel `settles`, when the body loots or is offered nothing."""
    if corpse is None or not settles or not InventoryService.unknown_item_ids(corpse_take(entity, state, corpse).items):
        return update
    return _note_unknown_item(update, state.tick, entity.id, corpse.id)


class InteractionSystem:
    """
    Law: Must follow Milestone B Runtime Signals Contract.
    Proof: Verified by mb_test_matrix.md and test_milestone_b_closure.py.
    VERIFIED v2: InteractionSystem
    """

    # V2 Engine Policy: Authoritative item weights for pressure enforcement
    ITEM_WEIGHTS: Dict[str, float] = {
        "WOOD": 2.0,
        "ORE": 5.0,
        "FISH": 1.0,
        "GOLD": 0.01,
        "__DEFAULT__": 1.0
    }

    @staticmethod
    def get_weight(item_kind: str) -> float:
        # VERIFIED v2: inventory_slots_and_weight
        return InteractionSystem.ITEM_WEIGHTS.get(item_kind, InteractionSystem.ITEM_WEIGHTS["__DEFAULT__"])

    @staticmethod
    def _proposed_items(state: AuthoritativeState, entity: EntityState, node: Optional[ResourceNodeState], ground_item: Optional[GroundItemState],
                        corpse: Optional[CorpseState]) -> Optional[List[ItemStack]]:
        """What completing the channel on a node, ground item or corpse would add to the inventory; None when the corpse holds nothing for this looter."""
        from src.core.state import ItemStack

        if node:
            return [ItemStack(node.yields_item, 1)]
        if ground_item:
            return ground_item.stack()  # a coin purse holds no item
        if corpse is None:
            return []
        return corpse_offer(entity, state, corpse)

    @staticmethod
    def _offered_items(state: AuthoritativeState, entity: EntityState, node: Optional[ResourceNodeState], ground_item: Optional[GroundItemState],
                       corpse: Optional[CorpseState]) -> Optional[List[ItemStack]]:
        """As `_proposed_items`, and None for a node with no charge left or whose item the body may not gather."""
        if node and (node.remaining_charges <= 0 or not can_gather_item(entity, node.yields_item)):
            return None
        return InteractionSystem._proposed_items(state, entity, node, ground_item, corpse)

    @staticmethod
    def can_take(state: AuthoritativeState, entity: EntityState, target_id: int) -> bool:
        """Whether `enforce` would let this body act on the node, ground item or corpse ``target_id``. A pure read: it counts and traces nothing."""
        node = state.resource_nodes.get(target_id)
        ground_item = state.ground_items.get(target_id) if not node else None
        corpse = state.corpses.get(target_id) if not node and not ground_item else None
        if not node and not ground_item and not corpse:
            return False
        offered = InteractionSystem._offered_items(state, entity, node, ground_item, corpse)
        return offered is not None and InventoryService.can_add_items(entity.inventory, offered)

    @staticmethod
    def enforce(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Refine the proposed update according to authoritative interaction laws.
        Logic ID: TOWN-005 (Partial rejection support via refined updates)
        Returns a new StateUpdate with enforced interaction outcomes.
        """
        refined_entity_updates = dict(update.entity_updates)
        refined_node_updates = dict(update.node_updates)
        chest_updates = dict(update.chest_updates)
        
        for e_id, ent_upd in update.entity_updates.items():
            if ent_upd.interaction is None:
                continue
            
            entity = state.entities.get(e_id)
            if not entity:
                continue

            if killed_this_tick(entity, ent_upd):  # a dead body completes nothing; its interaction ends, and that is not a rejection
                refined_entity_updates[e_id] = replace(ent_upd, interaction=InteractionUpdate(reset=True))
                continue

            # 1. Channeling & Proximity Laws
            current_target = entity.interaction.target_node_id
            proposed_target = ent_upd.interaction.target_node_id

            # Logic ID: TOWN-009 / TOWN-010 (Interrupted by damage or distance)
            if _interrupted(entity, ent_upd):
                # Force a reset update
                res_upd = InteractionUpdate(reset=True)
                refined_entity_updates[e_id] = replace(
                    ent_upd,
                    interaction=res_upd
                )
                
                # Audit rejections
                reason = "INTERACTION_RESET"
                new_rejections_delta = dict(update.rejections_delta)
                new_rejections_delta[reason] = new_rejections_delta.get(reason, 0) + 1
                update = replace(update, rejections_delta=new_rejections_delta)
                continue

            # 2. Progress Advancement
            if ent_upd.interaction.progress_delta >= 0:
                target_id = proposed_target if proposed_target is not None else current_target
                if target_id is None:
                    continue
                
                # Identify interaction target kind
                node = state.resource_nodes.get(target_id)
                ground_item = state.ground_items.get(target_id) if not node else None
                corpse = state.corpses.get(target_id) if not node and not ground_item else None
                chest = state.chests.get(target_id) if not node and not ground_item and not corpse else None
                
                if not node and not ground_item and not corpse and not chest:
                    refined_entity_updates[e_id] = replace(ent_upd, interaction=InteractionUpdate(reset=True))
                    continue

                new_progress = entity.interaction.progress + ent_upd.interaction.progress_delta
                required_ticks = node.required_ticks if node else 10
                
                # Capacity/Weight check before completion/intent emission
                proposed_items = list(chest.items) if chest else InteractionSystem._offered_items(state, entity, node, ground_item, corpse)
                update = _note_unknown_corpse_item(update, state, entity, corpse, _settles(ent_upd, proposed_items, new_progress >= required_ticks))
                if proposed_items is None:
                    update = _note_cannot_gather(update, entity, node)
                    refined_entity_updates[e_id] = replace(ent_upd, interaction=InteractionUpdate(reset=True))
                    continue

                if not InventoryService.can_add_items(entity.inventory, proposed_items):
                    refined_entity_updates[e_id] = replace(ent_upd, interaction=InteractionUpdate(reset=True))
                    # can_add_items is False for an unknown item id AND for lack of capacity. Only
                    # the unknown-id case is a content defect; record it through the authoritative
                    # rejection audit (counter + typed event) so it is loud without being fatal.
                    if InventoryService.unknown_item_ids(proposed_items):
                        update = _note_unknown_item(update, state.tick, e_id, target_id)
                    continue

                intents = list(ent_upd.resource_transfers)
                if not intents and new_progress >= required_ticks:
                    # Logic ID: TOWN-006 (Completion triggers intent)
                    # Implicit completion: Create intent from current target
                    from src.core.updates import ResourceTransferIntent
                    from src.core.state import ItemStack
                    items = []
                    source_kind = ""
                    if node:
                        # Logic ID: TOWN-007 (Resource transfer intent for node)
                        items = [ItemStack(node.yields_item, 1)]
                        source_kind = "NODE"
                    elif ground_item:
                        # Logic ID: TOWN-007 (Resource transfer intent for ground item)
                        items = ground_item.stack()
                        source_kind = "GROUND_ITEM"
                    elif corpse:
                        # Logic ID: TOWN-007 (Resource transfer intent for corpse)
                        items = proposed_items
                        source_kind = "CORPSE"
                    elif chest:
                        # Logic ID: TOWN-009 (Looting completion triggers intent)
                        # Logic ID: TOWN-020 (Explicit building interaction)
                        if chest.cooldown_remaining > 0:
                            refined_entity_updates[e_id] = replace(ent_upd, interaction=InteractionUpdate(reset=True))
                            continue
                        items = list(chest.items)
                        source_kind = "CHEST"
                        
                        # Set chest on cooldown
                        from src.core.updates import ChestUpdate
                        chest_updates[target_id] = ChestUpdate(
                            chest_id=target_id,
                            items_set=[], # Empty it
                            cooldown_set=chest.respawn_tick or 100
                        )
                    
                    intents = [ResourceTransferIntent(
                        source_id=target_id,
                        source_kind=source_kind,
                        items_add=items,
                        transfer_kind="AUTO"
                    )]

                if intents:
                    if len(intents) > len(ent_upd.resource_transfers):
                        refined_entity_updates[e_id] = replace(
                            ent_upd,
                            resource_transfers=intents,
                            interaction=InteractionUpdate(reset=True)
                        )
                    else:
                        # intents already present — still emit reset signal
                        refined_entity_updates[e_id] = replace(
                            ent_upd,
                            interaction=InteractionUpdate(reset=True)
                        )
                    continue

        return replace(
            update,
            entity_updates=refined_entity_updates,
            node_updates=refined_node_updates,
            chest_updates=chest_updates
        )

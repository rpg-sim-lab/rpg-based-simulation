# Compliance IDs: PROG-094, PROG-095, PROG-096, TOWN-014, TOWN-074, TOWN-075, TOWN-076
# Compliance IDs: TOWN-074, TOWN-075, TOWN-076
from __future__ import annotations
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from dataclasses import dataclass, fields, replace

from src.core.conservation import PayeeMissingCounts, ResourceTransactionResolver
from src.core.enums import ReasonCode
from src.core.resource_regrowth import REGROW_MODE
from src.core.state import CorpseState, IntentResult, ItemStack
from src.core.updates import EntityUpdate, StateUpdate, InventoryUpdate, RejectionEvent, ResourceTransferIntent, ChestUpdate, XpCredit, PurchaseNote
from src.core.inventory import InventoryService
from src.core.treasury import apply_transfer
from src.engine.carcass import RAW_MEAT_ITEM
from src.engine.own_land import after_meal
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

@dataclass
class _WorldRecords:
    """The tick's world records a transfer's effects are written to (``_apply_world_effects`` and ``_note_effects``)."""
    nodes: Dict[int, Any]
    reservations: Dict[Any, int]
    resources: Dict[str, float]
    buildings: Dict[int, Any]
    home_storage: Dict[int, Any]
    ground_rem: List[Any]
    corpses_rem: List[int]
    corpses_upd: List[Any]
    source_debits: Dict[int, InventoryUpdate]
    owed: List[Any]
    entities: Dict[int, EntityUpdate]  # the tick's pending entity updates, only read (what a dead body still holds)

    def copy(self) -> "_WorldRecords":
        """A shallow copy: the dicts and lists are new, their values are shared. That is safe because every value is
        replaced, never mutated in place. `entities` is shared too, because no transfer writes it."""
        written = {f.name: getattr(self, f.name) for f in fields(self) if f.name != "entities"}
        return replace(self, **{name: type(v)(v) for name, v in written.items()})


def _units_held(corpse: Any) -> Dict[str, int]:
    """The units of each item the corpse still holds."""
    held: Dict[str, int] = {}
    for stack in corpse.items:
        held[stack.item_id] = held.get(stack.item_id, 0) + stack.quantity
    return held


def _note_xp_credit(ent_upd: EntityUpdate, result: Any, intent: ResourceTransferIntent) -> EntityUpdate:
    """Notes on ``ent_upd`` the XP an accepted transfer gave (``xp_credits``), for observers: the transfer itself is cleared once resolved."""
    xp = (result.identity_update.evolution_points_delta if result.identity_update else 0) + (result.reward_update.xp_gain if result.reward_update else 0)
    if not xp and not intent.xp_grant:
        return ent_upd
    return replace(ent_upd, xp_credits=ent_upd.xp_credits + (XpCredit(amount=xp, source_kind=intent.source_kind, grant=intent.xp_grant),))


class ResourceTransactionSystem:
    """
    Engine-level system for resolving batch resource transfers.
    Coordinates between the Core Conservation laws and the Authoritative State.
    """

    @staticmethod
    def resolve_all(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """
        Processes all ResourceTransferIntents for all entities in the update.
        VERIFIED v2: resource_transaction_resolution
        """
        refined_entity_updates = dict(update.entity_updates)
        new_node_updates = dict(update.node_updates)
        new_chest_updates = dict(update.chest_updates)
        new_building_updates = dict(update.building_updates)
        new_home_storage_updates = dict(update.home_storage_updates)
        new_ground_items_remove = list(update.ground_items_remove)
        new_corpses_remove, new_corpses_update = list(update.corpses_remove), list(update.corpses_add_or_update)
        new_trace = list(update.transaction_trace)
        new_rejection_events = list(update.rejection_events)
        new_purchase_notes = list(update.purchase_notes)
        processed_ids = dict.fromkeys(update.processed_transaction_ids)  # ordered: a set of strings would follow PYTHONHASHSEED
        new_resource_updates = dict(update.resource_updates)
        new_owed = list(update.owed_add_or_update)  # debts a short treasury took on instead of paying a reward
        source_debits: Dict[int, InventoryUpdate] = {}  # what accepted transfers took from another entity's own inventory (an inheritance)

        world_events: list[WorldEvent] = []
        depleted_nodes: set[int] = set()

        # In-tick reservations to prevent double-spending/double-harvesting
        # Format: (kind, id) -> quantity_consumed
        reservations = {}

        # Phase E5.3: In-tick idempotency tracking
        in_tick_processed_ids: dict[str, None] = {}

        # Phase E5.8 Fix: Deterministic resolution order (by ID)
        for e_id in sorted(refined_entity_updates.keys()):
            entity = state.entities.get(e_id)
            if not entity: continue
            
            ent_upd = refined_entity_updates[e_id]
            if not ent_upd.resource_transfers:
                continue

            # If there was a sliding inventory update already (e.g. from previous intent)
            current_inventory = InventoryService.held_after(entity.inventory, ent_upd)

            # Phase 8: Transaction Grouping (LEG-RPG-1697)
            # Group intents by group_id. Independent intents get a unique group.
            groups: Dict[Optional[str], List[ResourceTransferIntent]] = {}
            group_order: List[Optional[str]] = []
            
            for intent in ent_upd.resource_transfers:
                gid = intent.group_id
                if gid not in groups:
                    groups[gid] = []
                    group_order.append(gid)
                groups[gid].append(intent)

            accumulated_inv_upd = ent_upd.inventory
            final_accumulated_inv_upd = accumulated_inv_upd
            final_intent_results = list(ent_upd.intent_results)

            for gid in group_order:
                group_intents = groups[gid]
                
                # If gid is None, these are independent intents
                if gid is None:
                    for intent in group_intents:
                        # 0. In-tick idempotency check
                        if intent.transaction_id and (intent.transaction_id in processed_ids or intent.transaction_id in in_tick_processed_ids):
                            final_intent_results.append(IntentResult(
                                transaction_id=intent.transaction_id, accepted=False, reason=ReasonCode.IDEMPOTENCY_VIOLATION,
                                source_kind=intent.source_kind, source_id=intent.source_id
                            ))
                            continue

                        result = ResourceTransactionResolver.resolve(
                            state, entity, intent,
                            inventory_override=current_inventory,
                            node_overrides=new_node_updates,
                            reservations=reservations,
                            treasury_pending=new_resource_updates,
                            building_pending=new_building_updates,
                            entity_pending=refined_entity_updates,
                            corpses_pending=new_corpses_update,
                            home_storage_pending=new_home_storage_updates
                        )
                        if result.accepted:
                            # Apply success (sliding)
                            if result.inventory_update:
                                final_accumulated_inv_upd = result.inventory_update.merge(final_accumulated_inv_upd) if final_accumulated_inv_upd else result.inventory_update
                                current_inventory = InventoryService.apply_update(current_inventory, result.inventory_update)
                            
                            # Apply other contingent updates
                            ent_upd = ResourceTransactionSystem._note_meal(state, entity, _note_xp_credit(ResourceTransactionSystem._merge_contingent_updates(ent_upd, result), result, intent), intent, world_events)
                            
                            # Apply world side effects
                            # Logic ID: TOWN-014 (Inventory additions and world removals are authoritative side effects)
                            ResourceTransactionSystem._apply_world_effects(
                                result, e_id, new_node_updates, new_building_updates,
                                new_home_storage_updates, new_ground_items_remove, new_corpses_remove, reservations, new_corpses_update
                            )
                            ResourceTransactionSystem._note_effects(result, new_resource_updates, source_debits, new_owed, intent)

                            ResourceTransactionSystem._note_depletion(state, result, new_node_updates, depleted_nodes, world_events)

                            ResourceTransactionSystem._count_gathered(result, new_resource_updates)

                            if intent.transaction_id:
                                in_tick_processed_ids[intent.transaction_id] = None
                                
                            ResourceTransactionSystem._note_accepted(intent, result, e_id, new_trace, final_intent_results)
                            ResourceTransactionSystem._note_purchase(intent, result, e_id, new_purchase_notes)
                        else:
                            reason_str = result.reason.name if hasattr(result.reason, 'name') else str(result.reason)
                            new_trace.append(f"TRANSACTION FAIL: {intent.source_kind} {intent.source_id} for Entity {e_id} - Reason: {reason_str}")
                            final_intent_results.append(IntentResult(
                                transaction_id=intent.transaction_id, accepted=False, reason=result.reason,
                                source_kind=intent.source_kind, source_id=intent.source_id
                            ))
                            # Audit Log (RPG-INFRA-200)
                            new_rejection_events.append(RejectionEvent(
                                tick=state.tick,
                                actor_id=e_id,
                                action_kind=intent.transfer_kind if hasattr(intent, 'transfer_kind') else "HARVEST",
                                reason=result.reason,
                                target_id=f"{intent.source_kind}:{intent.source_id}"
                            ))
                            # Audit rejections_delta
                            reason_key = result.reason.value if hasattr(result.reason, "value") else str(result.reason)
                            new_rejections_delta = dict(update.rejections_delta)
                            new_rejections_delta[reason_key] = new_rejections_delta.get(reason_key, 0) + 1
                            update = replace(update, rejections_delta=new_rejections_delta)
                else:
                    # Resolve group together
                    trial_results, all_accepted = ResourceTransactionSystem._trial_group(
                        state, entity, group_intents, current_inventory,
                        _WorldRecords(new_node_updates, reservations, new_resource_updates, new_building_updates, new_home_storage_updates,
                                      new_ground_items_remove, new_corpses_remove, new_corpses_update, source_debits, new_owed, refined_entity_updates))

                    if all_accepted:
                        # Commit all
                        for intent, res in trial_results:
                            new_trace.append(f"TRANSACTION ACCEPT (GROUP): {intent.source_kind} {intent.source_id} for entity {e_id}")
                            if res.inventory_update:
                                final_accumulated_inv_upd = res.inventory_update.merge(final_accumulated_inv_upd) if final_accumulated_inv_upd else res.inventory_update
                                current_inventory = InventoryService.apply_update(current_inventory, res.inventory_update)
                            
                            ent_upd = ResourceTransactionSystem._note_meal(state, entity, _note_xp_credit(ResourceTransactionSystem._merge_contingent_updates(ent_upd, res), res, intent), intent, world_events)
                            
                            ResourceTransactionSystem._apply_world_effects(
                                res, e_id, new_node_updates, new_building_updates,
                                new_home_storage_updates, new_ground_items_remove, new_corpses_remove, reservations, new_corpses_update
                            )
                            ResourceTransactionSystem._note_effects(res, new_resource_updates, source_debits, new_owed, intent)

                            ResourceTransactionSystem._note_depletion(state, res, new_node_updates, depleted_nodes, world_events)

                            ResourceTransactionSystem._count_gathered(res, new_resource_updates)
                            
                            if intent.transaction_id:
                                in_tick_processed_ids[intent.transaction_id] = None
                                
                            final_intent_results.append(IntentResult(
                                transaction_id=intent.transaction_id, accepted=True, reason=res.reason,
                                source_kind=intent.source_kind, source_id=intent.source_id
                            ))
                            ResourceTransactionSystem._note_purchase(intent, res, e_id, new_purchase_notes)
                    else:
                        # Rollback all (Reject all with GROUP_ROLLBACK or original reason)
                        for intent in group_intents:
                            # Find if this specific intent failed or was just rolled back
                            fail_res = next((r for i, r in trial_results if i == intent), None)
                            # If this was the one that failed, keep its reason. Otherwise, it's a group rollback.
                            reason = fail_res.reason if (fail_res and not fail_res.accepted) else ReasonCode.GROUP_ROLLBACK
                            
                            reason_str = reason.name if hasattr(reason, 'name') else str(reason)
                            new_trace.append(f"TRANSACTION FAIL (GROUP ROLLBACK): {intent.source_kind} {intent.source_id} for Entity {e_id} - Reason: {reason_str}")
                            final_intent_results.append(IntentResult(
                                transaction_id=intent.transaction_id, accepted=False, reason=reason,
                                source_kind=intent.source_kind, source_id=intent.source_id
                            ))
                            # Audit Log (RPG-INFRA-200)
                            new_rejection_events.append(RejectionEvent(
                                tick=state.tick,
                                actor_id=e_id,
                                action_kind=intent.transfer_kind if hasattr(intent, 'transfer_kind') else "HARVEST",
                                reason=reason,
                                target_id=f"{intent.source_kind}:{intent.source_id}"
                            ))
                            # Audit rejections_delta
                            reason_key = reason.value if hasattr(reason, "value") else str(reason)
                            new_rejections_delta = dict(update.rejections_delta)
                            new_rejections_delta[reason_key] = new_rejections_delta.get(reason_key, 0) + 1
                            update = replace(update, rejections_delta=new_rejections_delta)
                            
                            # Roll back quest state to ACTIVE if there was a quest reward intent in this failed group
                            if intent.source_kind == "QUEST" and intent.transfer_kind == "QUEST_REWARD":
                                if reason == ReasonCode.GROUP_ROLLBACK:
                                    from src.core.updates import QuestUpdate
                                    from src.core.quests import QuestStatus
                                    ent_upd = replace(ent_upd, quest=QuestUpdate(quest_id=str(intent.source_id), status_set=QuestStatus.ACTIVE))

            # Update the refined update for this entity
            refined_entity_updates[e_id] = replace(ent_upd, 
                inventory=final_accumulated_inv_upd,
                intent_results=final_intent_results,
                resource_transfers=[] # Clear intents after resolution (RPG-ECON-501)
            )
        ResourceTransactionSystem._apply_source_debits(refined_entity_updates, source_debits)
        existing_world_events = list(update.world_events_add)
        existing_world_events.extend(world_events)
        existing_world_events = ResourceTransactionSystem._without_decay_of_looted_bodies(existing_world_events, new_corpses_remove[len(update.corpses_remove):], new_corpses_update)
        return replace(update,
            entity_updates=refined_entity_updates,
            node_updates=new_node_updates,
            chest_updates=new_chest_updates,
            building_updates=new_building_updates,
            home_storage_updates=new_home_storage_updates,
            resource_updates=new_resource_updates,
            owed_add_or_update=new_owed,
            ground_items_remove=new_ground_items_remove,
            corpses_remove=new_corpses_remove,
            corpses_add_or_update=new_corpses_update,
            transaction_trace=new_trace,
            rejection_events=new_rejection_events,
            purchase_notes=new_purchase_notes,
            processed_transaction_ids=list(processed_ids | in_tick_processed_ids),
            world_events_add=existing_world_events
        )

    @staticmethod
    def _note_meal(state: AuthoritativeState, entity: EntityState, ent_upd: EntityUpdate, intent: ResourceTransferIntent, events: list) -> EntityUpdate:
        """What an accepted meal writes beyond the food itself: own land's rule (src/engine/own_land.py), judged where the body stood when the meal was checked. Once a tick: a second meal adds nothing."""
        if intent.transfer_kind != "EAT" or (ent_upd.navigation and ent_upd.navigation.home_fed_tick_set is not None):
            return ent_upd
        written = after_meal(state, entity, entity.navigation.position)
        if written is None:
            return ent_upd
        navigation, event = written
        if event is not None:
            events.append(event)
        return replace(ent_upd, navigation=ent_upd.navigation.merge(navigation) if ent_upd.navigation else navigation)

    @staticmethod
    def _without_decay_of_looted_bodies(events: list, removed_by_transfer: List[int], shrunk: List[CorpseState]) -> list:
        """MEAT_DECAYED and RESOURCE_DECAYED are records of what left the world by decay (decision 44). The world-dynamics step writes it before the transfers resolve, so it
        is brought to the applied outcome: a body an accepted loot took whole gets no record (the looter received the meat), and a body a meal or a part
        loot shrank on its decay tick is recorded with the meat it still holds, none when that is nothing."""
        taken_whole = {str(corpse_id) for corpse_id in removed_by_transfer}
        held = {str(c.id): _units_held(c) for c in shrunk}
        recorded = []
        for event in events:
            if event.category in (WorldEventCategory.MEAT_DECAYED, WorldEventCategory.RESOURCE_DECAYED):
                left = held.get(event.subject)
                units = None if left is None else left.get(event.payload.get("item_id", RAW_MEAT_ITEM), 0)
                if event.subject in taken_whole or units == 0:
                    continue
                if units is not None:
                    event = replace(event, payload={**event.payload, "quantity": float(units)})
            recorded.append(event)
        return recorded

    @staticmethod
    def _note_depletion(state: AuthoritativeState, result: Any, node_updates: Dict[int, Any], depleted: set, events: list) -> None:
        """Record a RESOURCE_DEPLETED event the first time this tick's accepted charges empty a node (the one place it is recorded); a node of the
        declared ``regrow`` mode also starts its bare wait here: ``respawn_cooldown`` ticks with no charges, nothing added when it ends."""
        if not result.node_update:
            return
        node_id = result.node_update.node_id
        node = state.resource_nodes.get(node_id)
        if node and node_id not in depleted and node.remaining_charges > 0 and node.remaining_charges + node_updates[node_id].charges_delta <= 0:
            events.append(WorldEvent(category=WorldEventCategory.RESOURCE_DEPLETED, tick=state.tick, region_id=None, subject=str(node_id), severity=1.0))
            depleted.add(node_id)
            if node.regrowth_mode == REGROW_MODE and node.respawn_cooldown > 0:  # a declared ``regrow`` node starts its bare wait here (owner row 59)
                node_updates[node_id] = replace(node_updates[node_id], cooldown_set=node.respawn_cooldown)

    @staticmethod
    def _apply_source_debits(entity_updates: Dict[int, EntityUpdate], source_debits: Dict[int, InventoryUpdate]) -> None:
        """Put what accepted transfers took from other entities' inventories onto those entities' updates."""
        for src_id in sorted(source_debits):
            held = entity_updates.get(src_id, EntityUpdate(entity_id=src_id))
            debit = source_debits[src_id]
            entity_updates[src_id] = replace(held, inventory=(held.inventory or InventoryUpdate()).taking(debit.items_remove, -debit.gold_delta))

    @staticmethod
    def _trial_group(state: AuthoritativeState, entity: EntityState, group_intents: List[ResourceTransferIntent], inventory: Any, world: _WorldRecords) -> tuple[list, bool]:
        """Trial-resolve one group (all or nothing) on a copy of the world records, so each intent sees what the group's earlier intents would
        take (a node charge, a reservation, treasury coin, a building purse or stock; Bible 03 §1). The live records are written only by the caller's
        commit loop, so a rejected group leaves them untouched. Returns the (intent, result) pairs up to the first rejection and whether all were accepted."""
        w = world.copy()
        trial_results = []
        for intent in group_intents:
            res = ResourceTransactionResolver.resolve(
                state, entity, intent, inventory_override=inventory, node_overrides=w.nodes, reservations=w.reservations,
                treasury_pending=w.resources, building_pending=w.buildings, entity_pending=w.entities, home_storage_pending=w.home_storage, corpses_pending=w.corpses_upd)
            trial_results.append((intent, res))
            if not res.accepted:
                return trial_results, False
            if res.inventory_update:
                inventory = InventoryService.apply_update(inventory, res.inventory_update)
            ResourceTransactionSystem._apply_world_effects(res, entity.id, w.nodes, w.buildings, w.home_storage, w.ground_rem, w.corpses_rem, w.reservations, w.corpses_upd)
            ResourceTransactionSystem._note_effects(res, w.resources, w.source_debits, w.owed)
        return trial_results, True

    @staticmethod
    def _note_accepted(intent: ResourceTransferIntent, result: Any, entity_id: int, trace: List[str], results: List[IntentResult]) -> None:
        """Record an accepted transfer on its entity: the trace line and the result. An heir who got nothing shows no inheritance (the goods stay on the body)."""
        got = result.inventory_update
        if intent.source_kind == "INHERIT" and got and not (got.items_add or got.gold_delta):
            return
        trace.append(f"TRANSACTION ACCEPT: {intent.source_kind} {intent.source_id} for entity {entity_id}")
        results.append(IntentResult(transaction_id=intent.transaction_id, accepted=True, reason=result.reason, source_kind=intent.source_kind, source_id=intent.source_id))

    @staticmethod
    def _count_gathered(res: Any, resource_updates: Dict[str, float]) -> None:
        """Global metrics tracking (PH10 Parity): how much of each item accepted transfers have moved."""
        for item in res.inventory_update.items_add if res.inventory_update else []:
            m_key = f"metric_total_{item.item_id.lower()}"
            resource_updates[m_key] = resource_updates.get(m_key, 0.0) + item.quantity

    @staticmethod
    def _note_purchase(intent: ResourceTransferIntent, result: Any, entity_id: int, notes: List[PurchaseNote]) -> None:
        """What an accepted shop purchase or repair itself moved (its own inventory update, not the body's whole change of the tick)."""
        moved = result.inventory_update
        if intent.source_kind == "SHOP_BUY" and moved is not None:
            notes.append(PurchaseNote(buyer_id=entity_id, item_ids=tuple(stack.item_id for stack in moved.items_add), coin_paid=-moved.gold_delta))
        elif intent.transfer_kind == "REPAIR" and result.equipment_update is not None:
            notes.append(PurchaseNote(buyer_id=entity_id, item_ids=(), coin_paid=0 if moved is None else -moved.gold_delta,
                                      mended=tuple(result.equipment_update.durability_delta.items()), with_kit=intent.source_kind == "CARRIED_KIT"))

    @staticmethod
    def _note_effects(res: Any, resource_updates: Dict[str, float], source_debits: Dict[int, InventoryUpdate], owed: list, intent: Optional[ResourceTransferIntent] = None) -> None:
        """Fold what an accepted transfer does beyond its own entity's inventory into the tick: a treasury change (into the same dict later
        transfers read their running balance from), what it took from another entity's inventory (an inheritance), and a debt it took on. A priced service that named no payee
        (``payee_missing``: nothing was debited) is counted in `PayeeMissingCounts`, keyed by the intent's source and transfer kinds (observability only, not durable state; src/core/conservation.py)."""
        if getattr(res, "payee_missing", False) and intent is not None:
            PayeeMissingCounts.note(intent.source_kind, intent.transfer_kind)
        if res.treasury_update:
            resource_updates.update(apply_transfer(resource_updates, res.treasury_update))
        if res.source_debit:
            d = res.source_debit
            source_debits[d.entity_id] = source_debits[d.entity_id].merge(d.inventory_update) if d.entity_id in source_debits else d.inventory_update
        if res.owed:
            owed.append(res.owed)

    @staticmethod
    def _merge_contingent_updates(ent_upd, res):
        """Helper to merge all contingent updates from a transaction result into an entity update."""
        if res.identity_update:
            ent_upd = replace(ent_upd, identity=ent_upd.identity.merge(res.identity_update) if ent_upd.identity else res.identity_update)
        if res.biological_update:
            ent_upd = replace(ent_upd, biological=ent_upd.biological.merge(res.biological_update) if ent_upd.biological else res.biological_update)
        if res.attributes_update:
            ent_upd = replace(ent_upd, attributes=ent_upd.attributes.merge(res.attributes_update) if ent_upd.attributes else res.attributes_update)
        if res.combat_update:
            ent_upd = replace(ent_upd, combat=ent_upd.combat.merge(res.combat_update) if ent_upd.combat else res.combat_update)
        if res.strategic_update:
            ent_upd = replace(ent_upd, strategic=ent_upd.strategic.merge(res.strategic_update) if ent_upd.strategic else res.strategic_update)
        if res.equipment_update:
            ent_upd = replace(ent_upd, equipment=ent_upd.equipment.merge(res.equipment_update) if ent_upd.equipment else res.equipment_update) 
        if res.reward_update:
            ent_upd = replace(ent_upd, reward=ent_upd.reward.merge(res.reward_update) if ent_upd.reward else res.reward_update)
        if res.quest_update:
            ent_upd = replace(ent_upd, quest=ent_upd.quest.merge(res.quest_update) if ent_upd.quest else res.quest_update)
        if res.readiness_update:
            ent_upd = replace(ent_upd, readiness_bonus=ent_upd.readiness_bonus + res.readiness_update)
        return ent_upd

    @staticmethod
    def _apply_world_effects(result, entity_id, nodes, buildings, home_storage, ground_rem, corpses_rem, reservations, corpses_upd: Optional[List[Any]] = None):
        """Helper to apply world side effects from a successful resolution."""
        if result.node_update:
            node_id = result.node_update.node_id
            existing = nodes.get(node_id)
            if existing:
                nodes[node_id] = replace(existing, charges_delta=existing.charges_delta + result.node_update.charges_delta)
            else:
                nodes[node_id] = result.node_update

        if result.building_update:
            b_id = result.building_update.building_id
            existing = buildings.get(b_id)
            if existing:
                buildings[b_id] = existing.merge(result.building_update)  # every field: the shift count and the reset must survive a second update to a building
            else:
                buildings[b_id] = result.building_update

        if result.home_storage_update:
            existing = home_storage.get(entity_id)
            if existing:
                home_storage[entity_id] = existing.merge(result.home_storage_update)
            else:
                home_storage[entity_id] = result.home_storage_update

        if result.ground_item_remove is not None:
            ground_rem.append(result.ground_item_remove)
            reservations[("GROUND_ITEM", result.ground_item_remove)] = 1
        
        ResourceTransactionSystem._apply_corpse_effects(result, corpses_rem, corpses_upd, reservations)

    @staticmethod
    def _apply_corpse_effects(result: Any, corpses_rem: List[int], corpses_upd: Optional[List[Any]], reservations: Dict[Any, int]) -> None:
        """A corpse a transfer emptied is removed; one it left partly eaten (decision 44) is replaced by its new state. Both lock the corpse."""
        if result.corpse_remove is not None:
            corpses_rem.append(result.corpse_remove)
            if corpses_upd is not None:  # what an earlier transfer of the tick left of this body goes with it, or the apply step would put it back
                corpses_upd[:] = [c for c in corpses_upd if c.id != result.corpse_remove]
            reservations[("CORPSE", result.corpse_remove)] = 1
        if result.corpse_update is not None and corpses_upd is not None:
            corpses_upd[:] = [c for c in corpses_upd if c.id != result.corpse_update.id] + [result.corpse_update]
            reservations[("CORPSE", result.corpse_update.id)] = 1

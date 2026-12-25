# Compliance IDs: PROG-005, TOWN-012, TOWN-079, TOWN-080, TOWN-081, TOWN-104, TOWN-105, TOWN-109, TOWN-110, TOWN-111, TOWN-126, TOWN-127, TOWN-128
# Compliance IDs: TOWN-079, TOWN-080, TOWN-081
from __future__ import annotations
from dataclasses import replace
from typing import Dict, List, Optional, Tuple
from src.core.state import (
    InventoryComponent, ItemStack, EntityState, EquipSlot, AuthoritativeState,
    ItemInstance, AcquiredMethod,
)
from src.core.items import ItemRegistry
from typing import TYPE_CHECKING
import logging

logger = logging.getLogger(__name__)
if TYPE_CHECKING:
    from src.core.updates import EntityUpdate, InventoryUpdate
    from src.core.update_models.resources import ResourceTransferIntent

# A sum of float weights can land a hair off an exact fit, and a different order of the same sum rounds differently; this much over the limit still fits.
WEIGHT_TOLERANCE = 1e-6


def units_that_fit(weight_now: float, max_weight: float, unit_weight: float, wanted: int) -> int:
    """How many of `wanted` units of `unit_weight` fit under `max_weight`: the one rule for weight room. A weightless unit always fits; a bag
    already over its limit takes nothing with weight."""
    if unit_weight <= 0:
        return wanted
    room = max_weight - weight_now + WEIGHT_TOLERANCE
    if room <= 0:
        return 0
    return max(0, min(wanted, int(room / unit_weight)))


def remove_stacks(items: List[ItemStack], removals: List[ItemStack]) -> List[ItemStack]:
    """`items` with each removal taken from the stacks of its item in bag order, across stacks; a stack taken to zero is gone. Never reads more than is there."""
    for remove_stack in removals:
        left = remove_stack.quantity
        kept: List[ItemStack] = []
        for existing in items:
            if left > 0 and existing.item_id == remove_stack.item_id:
                taken = min(existing.quantity, left)
                left -= taken
                if existing.quantity > taken:
                    kept.append(replace(existing, quantity=existing.quantity - taken))
                continue
            kept.append(existing)
        items = kept
    return items


def remove_then_carry(items: List[ItemStack], removals: List[ItemStack], adds: List[ItemStack]) -> Tuple[List[ItemStack], List[ItemStack]]:
    """`items` less `removals`, and `adds` less what the removals could not take from `items`. One update's removals may cover goods the same update
    adds (received and given away on one tick), so the shortfall comes out of the adds of that item, in their order. Returns (items, adds still to place)."""
    pending = list(adds)
    for removal in removals:
        short = removal.quantity - sum(s.quantity for s in items if s.item_id == removal.item_id)
        items = remove_stacks(items, [removal])
        for i, added in enumerate(pending):
            if short > 0 and added.item_id == removal.item_id:
                cancelled = min(short, added.quantity)
                pending[i] = replace(added, quantity=added.quantity - cancelled)
                short -= cancelled
    return items, [s for s in pending if s.quantity > 0]


class _WorkingBag:
    """A bag being filled by one transfer: its stacks, their weight and its limits. Placement goes unit weight by unit weight (`units_that_fit`)."""

    def __init__(self, items: List[ItemStack], max_slots: int, max_weight: float) -> None:
        self.items = list(items)
        self.max_slots = max_slots
        self.max_weight = max_weight
        self.weight: float = sum((d.weight * s.quantity for s in self.items if (d := ItemRegistry.get(s.item_id)) is not None), 0.0)

    def _take(self, unit_weight: float, wanted: int) -> int:
        amount = units_that_fit(self.weight, self.max_weight, unit_weight, wanted)
        self.weight += unit_weight * amount
        return amount

    def top_up(self, stack: ItemStack, stack_size: int, unit_weight: float) -> int:
        """Top up the part-full stacks of `stack`'s item in bag order; returns the units still to place."""
        remaining = stack.quantity
        for i, existing in enumerate(self.items):
            if remaining <= 0:
                break
            if existing.item_id == stack.item_id and existing.quantity < stack_size:
                amount = self._take(unit_weight, min(remaining, stack_size - existing.quantity))
                if amount > 0:
                    self.items[i] = replace(existing, quantity=existing.quantity + amount)
                    remaining -= amount
        return remaining

    def open_stacks(self, stack: ItemStack, remaining: int, stack_size: int, unit_weight: float) -> int:
        """Open new stacks of `stack`'s item while slots and weight allow; returns the units that did not fit."""
        while remaining > 0 and len(self.items) < self.max_slots:
            amount = self._take(unit_weight, min(remaining, stack_size))
            if amount <= 0:
                break
            self.items.append(replace(stack, quantity=amount))
            remaining -= amount
        return remaining


def place_stacks(items: List[ItemStack], max_slots: int, max_weight: float, stacks: List[ItemStack]) -> Tuple[List[ItemStack], List[ItemStack]]:
    """Place every stack of one transfer together, in order, against one working bag: each first tops up the part-full stacks of its item in bag order,
    then opens new stacks while slots remain, unit weight by unit weight (`units_that_fit`). Returns the new bag and what did not fit (unknown ids
    included). The room check and the apply step both use it, so what the check accepts the apply step stores in full."""
    bag = _WorkingBag(items, max_slots, max_weight)
    left_over: List[ItemStack] = []
    for stack in stacks:
        defn = ItemRegistry.get(stack.item_id)
        if defn is None:
            left_over.append(stack)
            continue
        remaining = bag.top_up(stack, defn.stack_size, defn.weight)
        remaining = bag.open_stacks(stack, remaining, defn.stack_size, defn.weight)
        if remaining > 0:
            left_over.append(replace(stack, quantity=remaining))
    return bag.items, left_over


def what_fits(bag: InventoryComponent, stacks: List[ItemStack]) -> List[ItemStack]:
    """The part of ``stacks`` that ``bag`` has room for, stack by stack."""
    _, left_over = place_stacks(list(bag.items), bag.max_slots, bag.max_weight, stacks)
    short: Dict[str, int] = {}
    for stack in left_over:
        short[stack.item_id] = short.get(stack.item_id, 0) + stack.quantity
    taken = []
    for stack in reversed(stacks):
        kept_back = min(stack.quantity, short.get(stack.item_id, 0))
        short[stack.item_id] = short.get(stack.item_id, 0) - kept_back
        if stack.quantity > kept_back:
            taken.append(replace(stack, quantity=stack.quantity - kept_back))
    return taken[::-1]


class InventoryService:
    """Service for managing inventory state and validation."""

    @staticmethod
    def apply_transfer(inventory: InventoryComponent, transfer: ResourceTransferIntent) -> InventoryComponent:
        from src.core.updates import InventoryUpdate
        upd = InventoryUpdate(
            items_add=transfer.items_add,
            items_remove=transfer.items_remove,
            gold_delta=transfer.gold_delta - transfer.gold_cost
        )
        return InventoryService.apply_update(inventory, upd)

    @staticmethod
    def calculate_total_weight(inventory: InventoryComponent) -> float:
        """Calculate total weight of all items in inventory."""
        total = 0.0
        for stack in inventory.items:
            item_id = stack.item_id if hasattr(stack, "item_id") else stack
            quantity = stack.quantity if hasattr(stack, "quantity") else 1
            defn = ItemRegistry.get(item_id)
            if defn:
                total += defn.weight * quantity
        return total

    @staticmethod
    def can_add_item(inventory: InventoryComponent, item_id: str, quantity: int) -> bool:
        """Whether `quantity` of `item_id` fits whole, by the same placement the apply step uses (TOWN-013, bounded capacity)."""
        return InventoryService.can_add_items(inventory, [ItemStack(item_id, quantity)])

    @staticmethod
    def unknown_item_ids(item_stacks: List[ItemStack]) -> List[str]:
        """Item ids in `item_stacks` that `ItemRegistry` does not know, in first-seen order.

        Pure read. `can_add_items` returns False both for an unknown id and for lack of capacity;
        callers that need to tell those apart (to surface the unknown-id case) ask this first.
        """
        unknown: List[str] = []
        for stack in item_stacks:
            if ItemRegistry.get(stack.item_id) is None and stack.item_id not in unknown:
                unknown.append(stack.item_id)
        return unknown

    @staticmethod
    def can_add_items(inventory: InventoryComponent, item_stacks: List[ItemStack]) -> bool:
        """Whether every stack fits whole, placed together by `place_stacks`, the placement the apply step uses: what this accepts, the apply step stores in full.
        False for an unknown item id (Law: unknown items cannot be added) and for lack of room (TOWN-012 weight pressure, slots)."""
        if InventoryService.unknown_item_ids(item_stacks):
            return False
        _, left_over = place_stacks(list(inventory.items), inventory.max_slots, inventory.max_weight, item_stacks)
        return not left_over

    @staticmethod
    def can_add_items_with_removals(inventory: InventoryComponent, items_add: List[ItemStack], items_remove: List[ItemStack]) -> bool:
        """Capacity after the removals, taken out the way the apply step takes them (`remove_then_carry`)."""
        items, adds = remove_then_carry(list(inventory.items), items_remove, items_add)
        return InventoryService.can_add_items(replace(inventory, items=items), adds)

    @staticmethod
    def can_equip_item(entity: EntityState, item_id: str, slot: EquipSlot) -> bool:
        """Check if an item can be equipped in the specified slot."""
        defn = ItemRegistry.get(item_id)
        if not defn:
            return False
            
        # Check if item has correct slot property
        required_slot = defn.properties.get("slot")
        if required_slot != slot:
            return False
            
    @staticmethod
    def held_after(inventory: InventoryComponent, ent_upd: Optional[EntityUpdate]) -> InventoryComponent:
        """What a body holds once its pending update of this tick is applied: the inventory it began the tick with, less what it paid, sold or ate, plus what it received."""
        if ent_upd is None or ent_upd.inventory is None:
            return inventory
        return InventoryService.apply_update(inventory, ent_upd.inventory)

    @staticmethod
    def apply_update(inventory: InventoryComponent, update: InventoryUpdate) -> InventoryComponent:
        """Apply authoritative updates to inventory, merging stacks and enforcing limits."""
        if not update.items_remove and not update.items_add:
            if update.gold_delta == 0:
                return inventory
            return replace(inventory, gold=max(0, inventory.gold + update.gold_delta))
            
        new_items, adds = remove_then_carry(list(inventory.items), update.items_remove, update.items_add)
        # What does not fit is dropped here; a caller checks with can_add_items first, which runs this same placement.
        new_items, _ = place_stacks(new_items, inventory.max_slots, inventory.max_weight, adds)
        return replace(
            inventory,
            items=new_items,
            gold=max(0, inventory.gold + update.gold_delta)
        )


class ItemInstanceService:
    """Per-tick stateful id allocator for ItemInstance minting, mirroring EntityGenerator._last_id
    (src/systems/world_systems/generator.py:28-32). Callers MUST construct exactly one
    ItemInstanceService(state) per tick/phase invocation and reuse that same instance across every
    maybe_create_instance() call within that invocation — never re-instantiate mid-tick — so that
    two mints in the same tick never read the same next_item_instance_id and collide. At the end
    of the phase, propose next_item_instance_id_set=<instance>.last_id + 1 in the StateUpdate only
    if at least one instance was actually minted (mirrors src/world/spawn.py:119's
    `next_entity_id_set=generator._last_id + 1 if entities_add else None`)."""

    def __init__(self, state: "AuthoritativeState"):
        self._last_id = state.next_item_instance_id - 1

    @property
    def last_id(self) -> int:
        return self._last_id

    def maybe_create_instance(
        self,
        item_id: str,
        significant: bool,
        owner_entity_id: int,
        tick: int,
        acquired_method: AcquiredMethod,
        state: "AuthoritativeState",
    ) -> Optional[ItemInstance]:
        """Pure construction only — does not mutate state. Caller must route the result through
        StateUpdate.item_instances_add_or_update + next_item_instance_id_set (using this
        instance's .last_id, see class docstring), applied only by ApplyPath.apply_generation.
        Returns None when `significant` is False (ordinary ItemStack path, unaffected) or when
        ENABLE_ITEM_INSTANCE_HISTORY is not ON. Does NOT increment/consume an id in either
        None-returning case."""
        if not significant:
            return None
        flags = getattr(state, "feature_flags", None) or {}
        if flags.get("ENABLE_ITEM_INSTANCE_HISTORY", "OFF") != "ON":
            return None
        self._last_id += 1
        return ItemInstance(
            instance_id=self._last_id,
            item_id=item_id,
            owner_history=[str(owner_entity_id)],
            acquired_tick=tick,
            acquired_method=acquired_method,
        )

from __future__ import annotations
from dataclasses import dataclass, field, replace
from typing import List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.models.inventory import ItemStack

@dataclass(frozen=True, slots=True)
class InventoryUpdate:
    """
    RESULT TYPE ONLY. 
    Updates to item container and currency.
    Law: Workers must NOT emit this directly for gold/items; use ResourceTransferIntent.
    """
    items_add: List[ItemStack] = field(default_factory=list)
    items_remove: List[ItemStack] = field(default_factory=list)
    gold_delta: int = 0
    
    def merge(self, other: InventoryUpdate) -> InventoryUpdate:
        """Merge another InventoryUpdate into this one."""
        return replace(self,
            items_add=self.items_add + other.items_add,
            items_remove=self.items_remove + other.items_remove,
            gold_delta=self.gold_delta + other.gold_delta
        )

    def taking(self, items: List[ItemStack], gold: int) -> InventoryUpdate:
        """This update with `items` and `gold` then taken out of what the inventory holds after it. A stack this same update adds is cancelled first:
        the apply step removes before it adds, so a plain removal of a stack that only arrives this tick would find nothing and leave a copy behind."""
        adds, removes = list(self.items_add), list(self.items_remove)
        for stack in items:
            left = stack.quantity
            for i, added in enumerate(adds):
                cancelled = min(left, added.quantity) if added.item_id == stack.item_id else 0
                adds[i] = replace(added, quantity=added.quantity - cancelled)
                left -= cancelled
            if left > 0:
                removes.append(replace(stack, quantity=left))
        return replace(self, items_add=[s for s in adds if s.quantity > 0], items_remove=removes, gold_delta=self.gold_delta - gold)

    def is_noop(self) -> bool:
        return not self.items_add and not self.items_remove and self.gold_delta == 0


@dataclass(frozen=True, slots=True)
class ItemInstanceUpdate:
    """RESULT TYPE ONLY. Appends a new owner to an existing ItemInstance's owner_history.
    Law: only ApplyPath may consume this — no direct mutation of a live ItemInstance.

    CONTRACT (see plan.md Step 4, 'ItemInstanceUpdate.merge() — resolved'): StateUpdate.merge_many
    combines item_instance_updates by plain last-write-wins dict overwrite per instance_id, NOT
    by combining owner_history_append values. At most one ItemInstanceUpdate per instance_id per
    tick is supported today. Proposing two updates for the same instance_id within the same tick
    will silently keep only the last one merged — acceptable only because this ticket ships zero
    real production call sites that mint or transfer ItemInstances. A future ticket must add real
    per-instance merge semantics (e.g. concatenating owner_history_append in order) before any
    production caller can propose more than one transfer per instance per tick.
    """
    instance_id: int
    owner_history_append: Optional[str] = None

    def is_noop(self) -> bool:
        return self.owner_history_append is None

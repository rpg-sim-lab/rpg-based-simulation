"""What a dead body leaves to eat (decision 44): raw meat sized by the body's kind, declared in content.

A body is a body: any death leaves its meat, whatever the cause. The meat is a typed source in the conservation ledger
(`MEAT_FROM_BODY`) and a sink when a corpse is cleaned up with meat still on it (`MEAT_DECAYED`).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, List, Optional, Tuple

from src.core.inventory import what_fits
from src.core.items import ItemRegistry
from src.core.models.inventory import ItemKind, ItemStack
from src.core.species import species_of
from src.engine.appraisal import kind_can_eat_item, refuses_body
from src.engine.behavior_consumers import get_catalog, get_kind_properties

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, CorpseState, EntityState

RAW_MEAT_ITEM = "raw_meat"
CORPSE_ID_BASE = 1000000  # a dead body's corpse has the id CORPSE_ID_BASE + the dead entity's id
# Typed ledger kinds (Bible 03 section 3.2): where meat enters the world, and where it leaves other than by a CORPSE_FOOD or CORPSE transfer.
MEAT_SOURCE_BODY_AT_DEATH = "BODY_AT_DEATH"
MEAT_SINK_CORPSE_DECAY = "CORPSE_DECAY"


def body_meat(entity: "EntityState") -> List[ItemStack]:
    """The raw meat stack a dead ``entity`` leaves, or none when its body feeds no meat (read once per death, from content)."""
    _, body = get_kind_properties(species_of(entity))
    if body is None or body.meat_yield <= 0 or "meat" not in (body.edible_as or ()):
        return []
    return [ItemStack(item_id=RAW_MEAT_ITEM, quantity=int(body.meat_yield))]


def body_yield(entity: "EntityState") -> List[ItemStack]:
    """The other stacks a dead ``entity`` leaves, by what its body is made of: the species' ``yields``, else its body model's, each in the item's quantity for
    the body's size (none for a size the item gives nothing)."""
    species, body = get_kind_properties(species_of(entity))
    if body is None:
        return []
    catalog = get_catalog()
    item_ids = species.yields if species.yields is not None else body.yields
    amounts = [(item_id, int((catalog.get_item(item_id).quantity_by_size or {}).get(body.size, 0))) for item_id in item_ids]
    return [ItemStack(item_id=item_id, quantity=quantity) for item_id, quantity in amounts if quantity > 0]


@dataclass(frozen=True)
class CorpseTake:
    """What a looter may take from a corpse: the stacks, and whether nothing at all is left for it (only refused stacks and no coin)."""

    items: List[ItemStack]
    nothing: bool


def corpse_take(taker: "EntityState", state: "AuthoritativeState", corpse: "CorpseState") -> CorpseTake:
    """The food taboo applied where a body takes an item (owner #1093 7859255892 pt2): raw meat on the corpse of a kind the taker's taboos forbid stays on it.
    An item records no origin, so this is the last point the body it came from is known. The rule is per corpse, so meat the dead was carrying is refused with its own.
    A dead body no longer in state refuses nothing, as eating in place does."""
    dead = state.entities.get(corpse.original_entity_id)
    refused = dead is not None and refuses_body(taker, dead)
    items = [s for s in corpse.items if not (refused and s.item_id == RAW_MEAT_ITEM)]
    return CorpseTake(items=items, nothing=len(items) < len(corpse.items) and not items and corpse.gold <= 0)


# The order a looter fills its bag in, after the food it may eat itself.
_TAKE_ORDER = (ItemKind.CONSUMABLE, ItemKind.WEAPON, ItemKind.ARMOR, ItemKind.MATERIAL, ItemKind.CURRENCY, ItemKind.OTHER)


def corpse_offer(taker: "EntityState", state: "AuthoritativeState", corpse: "CorpseState") -> Optional[List[ItemStack]]:
    """The stacks ``taker`` takes from ``corpse`` now: what ``corpse_take`` allows, as far as its bag has room, unit by unit, food it may eat first. None when
    there is nothing for it: the body holds nothing it may take, or nothing of it fits and there is no coin."""
    take = corpse_take(taker, state, corpse)
    if take.nothing:
        return None
    species = species_of(taker)

    def rank(stack: ItemStack) -> Tuple[bool, int, str]:
        defn = ItemRegistry.get(stack.item_id)
        kind = defn.kind if defn is not None else ItemKind.OTHER
        return (not kind_can_eat_item(species, stack.item_id), _TAKE_ORDER.index(kind), stack.item_id)

    fitted = what_fits(taker.inventory, sorted(take.items, key=rank))
    if take.items and not fitted and corpse.gold <= 0:
        return None
    return fitted


def lootable_corpse(taker: "EntityState", state: "AuthoritativeState", mapped: "CorpseState",
                    takes: Optional[Callable[["CorpseState"], bool]] = None) -> Optional["CorpseState"]:
    """The corpse ``taker`` may start looting at ``mapped``'s position: ``mapped`` itself, else the highest-id other corpse there with something for it,
    else none. So a body never channels on a corpse it would refuse, and a refused corpse does not hide another.
    ``takes`` is the test a corpse has to pass; the default asks only whether it holds something for this body, not whether that fits."""
    wanted = takes or (lambda c: not corpse_take(taker, state, c).nothing)
    if wanted(mapped):
        return mapped
    others = [c for c in state.corpses.values() if c.position == mapped.position and c.id != mapped.id and wanted(c)]
    return max(others, key=lambda c: c.id, default=None)

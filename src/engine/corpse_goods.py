"""What a corpse's goods become when the body leaves the world (ch03 conservation): coin to a purse, raw meat to the typed sink, every other stack to a ground item."""
# Compliance IDs: ECON-001
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, List, Optional, Set

from src.core.state import GroundItemState
from src.engine.carcass import RAW_MEAT_ITEM

if TYPE_CHECKING:
    from src.core.models.world_records import CorpseState
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate

_CORPSE_SOURCES = ("CORPSE", "CORPSE_FOOD")


@dataclass(frozen=True)
class CorpseRemains:
    """The goods of one corpse as records: the purse, the ground items, the raw meat that goes out through the typed sink, and the next free item id."""

    purse: Optional[GroundItemState]
    ground_items: tuple[GroundItemState, ...]
    meat_left: float
    next_item_id: int


def corpse_remains(corpse: CorpseState, tick: int, next_item_id: int) -> CorpseRemains:
    """The remains of `corpse` leaving at `tick`: nothing is lost.

    Coin becomes a purse that takes the corpse's id (the body is gone, so its id is free) and carries whose body it fell from and when; raw meat is
    returned as `meat_left` for the caller to send out through the MEAT_DECAYED sink; every other stack becomes a ground item at the corpse tile with ids
    from `next_item_id` on. Pure: it reads the corpse and changes nothing, and it must only be called for a corpse that leaves by the APPLIED outcome of
    the tick (never at world_dynamics time, where a loot or meal may still undo the decay)."""
    dropped_tick = tick + 1
    purse = None
    if corpse.gold > 0:
        purse = GroundItemState(id=corpse.id, item_id="", quantity=0, position=corpse.position, gold=corpse.gold,
                                source_entity_id=corpse.original_entity_id, dropped_tick=dropped_tick)
    items: List[GroundItemState] = []
    meat = 0.0
    item_id = next_item_id
    for stack in sorted(corpse.items, key=lambda s: s.item_id):
        if stack.item_id == RAW_MEAT_ITEM:
            meat += stack.quantity
        elif stack.quantity > 0:
            items.append(GroundItemState(id=item_id, item_id=stack.item_id, quantity=stack.quantity, position=corpse.position,
                                         source_entity_id=corpse.original_entity_id, dropped_tick=dropped_tick))
            item_id += 1
    return CorpseRemains(purse=purse, ground_items=tuple(items), meat_left=float(meat), next_item_id=item_id)


def decays_this_tick(corpse: CorpseState, tick: int) -> bool:
    """Whether `corpse` reaches its decay tick in the state that follows `tick` (the apply step removes it by the same rule)."""
    return tick + 1 >= corpse.decay_tick


def decay_triggers_phase(phase_name: str, state: AuthoritativeState) -> bool:
    """The resource_transactions phase also runs on a tick where a corpse decays: its goods are left at the end of that phase, and a clean dirty set must not skip it."""
    return phase_name == "resource_transactions" and any(decays_this_tick(c, state.tick) for c in state.corpses.values())


def leave_decayed_goods(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
    """`update` with the coin and the items of each corpse that decays this tick left on the ground at its tile (raw meat leaves through the MEAT_DECAYED event,
    written with the decay itself). Run it once a tick, after the transfers resolved: a body that an accepted loot or meal touched is not included. What was
    taken has its new owner, and what was left went back into the world as a smaller body, which leaves its goods when that one decays."""
    kept = _bodies_a_transfer_touched(update) | {c.id for c in update.corpses_add_or_update}
    next_item_id = first_item_id = max(state.next_item_instance_id, update.next_item_instance_id_set or 0)
    ground: List[GroundItemState] = []
    for corpse_id in sorted(state.corpses):
        corpse = state.corpses[corpse_id]
        if corpse_id in kept or not decays_this_tick(corpse, state.tick):
            continue
        remains = corpse_remains(corpse, state.tick, next_item_id)
        next_item_id = remains.next_item_id
        # The purse last: a body acts on the last thing left on a tile, and coin always fits, so an item it cannot carry does not keep it from the coin.
        ground.extend([*remains.ground_items, *([remains.purse] if remains.purse is not None else [])])
    if not ground:
        return update
    return replace(
        update,
        ground_items_add_or_update=[*update.ground_items_add_or_update, *ground],
        next_item_instance_id_set=next_item_id if next_item_id > first_item_id else update.next_item_instance_id_set,
    )


def _bodies_a_transfer_touched(update: StateUpdate) -> Set[int]:
    """The ids of the corpses that an accepted loot or meal of this tick took from."""
    return {int(r.source_id) for upd in update.entity_updates.values() for r in upd.intent_results if r.accepted and r.source_kind in _CORPSE_SOURCES}

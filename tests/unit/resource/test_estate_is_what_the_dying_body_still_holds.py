"""The estate follows the body's pending update of the death tick, from the resource phase through the lifecycle phase to the apply step (EXCH-02): what it paid, sold or ate is gone, what it received is included."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent
from src.core.treasury import total_coin
from src.core.update_models.combat import CombatUpdate
from src.core.update_models.inventory import InventoryUpdate
from src.core.updates import EntityUpdate, ResourceTransferIntent, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.economy import ResourceTransactionSystem
from src.engine.pipeline import _resolve_death_transfers
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem
from tests.helpers.entities import stack
from tests.helpers.own_yield import without_own_yield

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("unit")]

DEAD, HEIR, NEXT_HEIR, INN = 5, 6, 7, 50


KILLING_BLOW = CombatUpdate(outcome_kind="KILL", hp_delta=-1000.0, alive_set=False)


def _state(heir_id=HEIR, heir_dies=False, of_old_age=True, **heir_inventory):
    def body(i, x, inventory, old, heir=None):
        e = V2EntityBuilder(i).kind("human").location(x, 5.0).lifecycle(active=True, age_ticks=100 if old else 0, max_age_ticks=100, heir_entity_id=heir).build()
        return replace(e, inventory=inventory)
    bodies = [body(DEAD, 5.0, InventoryComponent(gold=10, items=[stack("wood", 2), stack("iron_ore", 1)]), of_old_age, heir_id),
              body(heir_id, 40.0, InventoryComponent(**heir_inventory), heir_dies, NEXT_HEIR if heir_dies else None), body(NEXT_HEIR, 60.0, InventoryComponent(), False)]
    return AuthoritativeState(tick=5, seed=42, entities={b.id: b for b in bodies}, buildings={INN: BuildingState(id=INN, kind="inn", position=(5.0, 5.0), functional=True)})


def _tick(state, pending):
    return _apply(state, StateUpdate(entity_updates={DEAD: pending}))


def _apply(state, update):
    update = ResourceTransactionSystem.resolve_all(state, update)
    return ApplyPath.apply_generation(state, _resolve_death_transfers(state, LifecycleSystem.resolve_lifecycle(state, update)), next_tick=state.tick + 1)


def _goods(state, body_id):
    """What is still the dead body's: on its record or on its corpse, its own meat and its body's own materials aside."""
    gold, items = _holds(state, body_id)
    for corpse in (c for c in state.corpses.values() if c.original_entity_id == body_id):
        rest = without_own_yield(corpse.items, state.entities[body_id])
        del rest["raw_meat"]
        gold, items = gold + corpse.gold, Counter(items) + rest
    return gold, dict(items)


def _holds(state, body_id):
    inventory = state.entities[body_id].inventory
    return inventory.gold, {s.item_id: s.quantity for s in inventory.items}


MEAL = EntityUpdate(entity_id=DEAD, resource_transfers=[ResourceTransferIntent(source_id=INN, source_kind="TOWN_SERVICE", gold_cost=5, transfer_kind="EAT", transaction_id="meal")])


@pytest.mark.parametrize("of_old_age", (True, False), ids=("old_age", "killed"))
@pytest.mark.parametrize("heir_id", (4, HEIR), ids=("heir_resolves_first", "heir_resolves_last"))
@pytest.mark.parametrize("pending, held", [
    (EntityUpdate(entity_id=DEAD), (10, {"wood": 2, "iron_ore": 1})),
    (MEAL, (5, {"wood": 2, "iron_ore": 1})),
    (EntityUpdate(entity_id=DEAD, inventory=InventoryUpdate(gold_delta=7)), (17, {"wood": 2, "iron_ore": 1})),
    (EntityUpdate(entity_id=DEAD, inventory=InventoryUpdate(items_remove=[stack("iron_ore", 1)])), (10, {"wood": 2})),
    (EntityUpdate(entity_id=DEAD, inventory=InventoryUpdate(items_add=[stack("wood", 3), stack("herb", 1)])), (10, {"wood": 5, "iron_ore": 1, "herb": 1})),
    (EntityUpdate(entity_id=DEAD, inventory=InventoryUpdate(items_remove=[stack("wood", 2), stack("iron_ore", 1)], gold_delta=-10)), (0, {})),
], ids=("no_trade", "pays", "is_paid", "loses_an_item", "gains_items", "spends_everything"))
def test_the_heir_gets_what_the_body_holds_after_the_tick(heir_id, pending, held, of_old_age):
    state = _state(heir_id, of_old_age=of_old_age)
    after = _tick(state, pending if of_old_age else replace(pending, combat=KILLING_BLOW))
    assert not after.entities[DEAD].lifecycle.active
    assert _holds(after, heir_id) == held
    assert _goods(after, DEAD) == (0, {}), "nothing is copied onto the body"
    corpse, = after.corpses.values()
    assert "bone" not in _holds(after, heir_id)[1], "a body's own materials never go to its heir"
    if of_old_age:  # the heir took it all, so the corpse holds its own meat and bone only
        assert (corpse.gold, [(s.item_id, s.quantity) for s in corpse.items if s.item_id != "raw_meat"]) == (0, [("bone", 1)])


def test_the_heir_with_no_room_still_takes_the_coin_and_the_goods_stay_with_the_body():
    state = _state(max_slots=0, of_old_age=False)
    after = _tick(state, EntityUpdate(entity_id=DEAD, combat=KILLING_BLOW, inventory=InventoryUpdate(items_add=[stack("wood", 3)], gold_delta=7)))
    assert _holds(after, HEIR) == (17, {})
    assert _goods(after, DEAD) == (0, {"wood": 5, "iron_ore": 1})


@pytest.mark.parametrize("heir_id", (4, HEIR), ids=("heir_resolves_first", "heir_resolves_last"))
def test_an_heir_that_dies_on_the_same_tick_takes_nothing(heir_id):
    """The estate stays on the first body; the dying heir passes on what was its own."""
    state = _state(heir_id, heir_dies=True, gold=3, items=[stack("wood", 1)])
    after = _tick(state, MEAL)
    assert _holds(after, NEXT_HEIR) == (3, {"wood": 1})
    assert _goods(after, heir_id) == (0, {})
    assert _goods(after, DEAD) == (5, {"wood": 2, "iron_ore": 1})
    assert total_coin(after) == total_coin(state)


def test_what_the_heir_receives_on_the_death_tick_takes_room_from_the_estate():
    state = _state(max_slots=1, of_old_age=False)
    after = _apply(state, StateUpdate(entity_updates={DEAD: EntityUpdate(entity_id=DEAD, combat=KILLING_BLOW),
                                                     HEIR: EntityUpdate(entity_id=HEIR, inventory=InventoryUpdate(items_add=[stack("herb", 1)]))}))
    assert _holds(after, HEIR) == (10, {"herb": 1})
    assert _goods(after, DEAD) == (0, {"wood": 2, "iron_ore": 1})


def test_an_estate_of_which_nothing_fits_is_not_counted_as_a_refusal():
    state = _state(max_slots=0, of_old_age=False)
    update = StateUpdate(entity_updates={DEAD: EntityUpdate(entity_id=DEAD, combat=KILLING_BLOW, inventory=InventoryUpdate(gold_delta=-10))})
    update = _resolve_death_transfers(state, LifecycleSystem.resolve_lifecycle(state, ResourceTransactionSystem.resolve_all(state, update)))
    assert not update.entity_updates[HEIR].intent_results and not update.rejection_events, "neither an inheritance nor a refusal"
    after = ApplyPath.apply_generation(state, update, next_tick=state.tick + 1)
    assert _holds(after, HEIR) == (0, {}) and _holds(after, DEAD) == (0, {}), "none on the heir, none left on the dead record"
    (corpse,) = after.corpses.values()
    assert (corpse.gold, {s.item_id: s.quantity for s in corpse.items if s.item_id != "raw_meat"}) == (0, {"wood": 2, "iron_ore": 1, "bone": 1}), "all of it is on the corpse, so the total is unchanged"
    later = LifecycleSystem.resolve_lifecycle(after, StateUpdate())
    assert not any(e.resource_transfers for e in later.entity_updates.values()), "the estate is settled: not tried again"
    end = ApplyPath.apply_generation(after, later, next_tick=after.tick + 1)
    assert list(end.corpses) == list(after.corpses) and _goods(end, DEAD) == _goods(after, DEAD)


def test_a_body_cannot_be_looted_on_the_tick_it_dies():
    """The body to loot is built when the tick is applied, after the heir took the estate, so a loot aimed at it on that tick finds nothing."""
    state = _state(of_old_age=False)
    loot = ResourceTransferIntent(source_id=1000000 + DEAD, source_kind="CORPSE", transfer_kind="LOOT", items_add=[stack("wood", 2)], gold_delta=10, transaction_id="loot")
    update = StateUpdate(entity_updates={DEAD: EntityUpdate(entity_id=DEAD, combat=KILLING_BLOW), NEXT_HEIR: EntityUpdate(entity_id=NEXT_HEIR, resource_transfers=[loot])})
    after = _apply(state, update)
    assert 1000000 + DEAD in after.corpses, "the body the loot named exists once the tick is applied"
    assert _holds(after, NEXT_HEIR) == (0, {})
    assert _holds(after, HEIR) == (10, {"wood": 2, "iron_ore": 1})


def test_taking_a_stack_that_arrives_in_the_same_update_cancels_its_arrival():
    pending = InventoryUpdate(items_add=[stack("wood", 3)], items_remove=[stack("herb", 1)], gold_delta=4)
    taken = pending.taking([stack("wood", 5)], 9)
    assert (taken.items_add, taken.items_remove, taken.gold_delta) == ([], [stack("herb", 1), stack("wood", 2)], -5)

"""What a looter is offered and what the resolver moves (TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS)."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.enums import ReasonCode
from src.core.state import AuthoritativeState, CorpseState, InventoryComponent, ItemStack
from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate, InventoryUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.carcass import corpse_offer
from src.engine.economy import ResourceTransactionSystem
from src.engine.interaction import UNKNOWN_ITEM_REJECTION_KEY, InteractionSystem
from src.engine.pipeline_phases.body_actions import BodyActionPhase

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("unit")]

BODY, WHERE = 1000001, (11.0, 10.0)


def _looter(eid=9, *, slots=16, holding=(), species=None):
    builder = V2EntityBuilder(eid).kind("hero").location(*WHERE).combat(alive=True, hp=10)
    if species:
        builder = builder.identity(properties={"species_id": species})
    entity = builder.build()
    return replace(entity, inventory=InventoryComponent(items=[ItemStack(i, q) for i, q in holding], max_slots=slots))


def _body(items, gold=0):
    return CorpseState(id=BODY, original_entity_id=1, position=WHERE, items=[ItemStack(i, q) for i, q in items], decay_tick=500, gold=gold)


def _world(corpse, *looters):
    return AuthoritativeState(tick=5, seed=1, entities={e.id: e for e in looters}, corpses={corpse.id: corpse})


def _count(stacks):
    total = Counter()
    for stack in stacks:
        total[stack.item_id] += stack.quantity
    return +total


def _loot(state, asked):
    """Each looter in `asked` sends a CORPSE transfer for those stacks on one tick -> (state after the tick, resolved update)."""
    update = StateUpdate(entity_updates={
        eid: EntityUpdate(entity_id=eid, resource_transfers=[ResourceTransferIntent(source_id=BODY, source_kind="CORPSE", items_add=[ItemStack(i, q) for i, q in stacks])])
        for eid, stacks in asked.items()})
    resolved = ResourceTransactionSystem.resolve_all(state, update)
    return ApplyPath.apply_generation(state, resolved, next_tick=state.tick + 1), resolved


def test_a_looter_takes_the_units_that_fit_and_the_body_keeps_the_rest_and_its_decay_tick():
    body, looter = _body([("wood", 13), ("wood", 15)], gold=3), _looter(slots=1)
    offer = corpse_offer(looter, _world(body, looter), body)
    assert _count(offer) == {"wood": 20}
    after, _ = _loot(_world(body, looter), {9: [("wood", 20)]})
    assert _count(after.entities[9].inventory.items) == {"wood": 20} and after.entities[9].inventory.gold == 3
    left = after.corpses[BODY]
    assert (_count(left.items), left.gold, left.decay_tick) == ({"wood": 8}, 0, 500)


def test_the_take_does_not_depend_on_the_order_of_the_stacks_on_the_body():
    looter = _looter(slots=1)
    goods = [("wood", 4), ("iron_ore", 3), ("iron_sword", 1)]
    offers = [_count(corpse_offer(looter, _world(body, looter), body)) for body in (_body(goods), _body(goods[::-1]))]
    assert offers[0] == offers[1] == {"iron_sword": 1}, "weapons before materials"


def test_food_the_body_may_eat_comes_first():
    body, looter = _body([("iron_sword", 1), ("raw_meat", 2)]), _looter(slots=1, species="wolf")
    assert _count(corpse_offer(looter, _world(body, looter), body)) == {"raw_meat": 2}


def test_a_rest_nothing_fits_and_no_coin_is_not_offered_and_a_coin_alone_still_is():
    full = _looter(slots=1, holding=[("iron_ore", 1)])
    body, rich = _body([("wood", 2)]), _body([("wood", 2)], gold=1)
    assert corpse_offer(full, _world(body, full), body) is None and not InteractionSystem.can_take(_world(body, full), full, BODY)
    assert corpse_offer(full, _world(rich, full), rich) == []


def test_two_looters_on_one_tick_the_second_takes_what_the_first_left():
    first, second = _looter(9, slots=1), _looter(10)
    after, resolved = _loot(_world(_body([("wood", 28)]), first, second), {9: [("wood", 28)], 10: [("wood", 28)]})
    assert [_count(after.entities[i].inventory.items)["wood"] for i in (9, 10)] == [20, 8]
    assert BODY not in after.corpses, "emptied by the second: the first looter's part-left copy is not put back"
    assert BODY in resolved.corpses_remove and not resolved.corpses_add_or_update


def test_a_looter_after_the_body_is_emptied_is_refused():
    first, second = _looter(9), _looter(10)
    after, resolved = _loot(_world(_body([("wood", 5)]), first, second), {9: [("wood", 5)], 10: [("wood", 5)]})
    assert not after.entities[10].inventory.items
    assert [r.accepted for r in resolved.entity_updates[10].intent_results] == [False]


def test_a_bag_filled_earlier_in_the_tick_takes_a_part():
    looter = _looter(slots=1)
    state = _world(_body([("wood", 10)]), looter)
    received = InventoryUpdate(items_add=[ItemStack("wood", 15)])  # pending of this tick, before the loot resolves
    loot = ResourceTransferIntent(source_id=BODY, source_kind="CORPSE", items_add=[ItemStack("wood", 10)])
    update = StateUpdate(entity_updates={9: EntityUpdate(entity_id=9, inventory=received, resource_transfers=[loot])})
    resolved = ResourceTransactionSystem.resolve_all(state, update)
    after = ApplyPath.apply_generation(state, resolved, next_tick=6)
    assert _count(after.entities[9].inventory.items) == {"wood": 20}
    assert _count(after.corpses[BODY].items) == {"wood": 5}


def test_a_refusal_for_room_names_the_bag():
    full = _looter(slots=1, holding=[("iron_ore", 1)])
    after, resolved = _loot(_world(_body([("wood", 2)]), full), {9: [("wood", 2)]})
    assert [r.reason for r in resolved.entity_updates[9].intent_results] == [ReasonCode.INVENTORY_FULL]
    assert _count(after.corpses[BODY].items) == {"wood": 2}


@pytest.mark.parametrize("goods, offered", [([("no_such_item", 1), ("wood", 1)], True), ([("no_such_item", 1)], False)])
def test_an_unknown_item_on_a_body_is_named_once_when_the_body_loots_or_when_nothing_is_offered(goods, offered):
    looter = _looter()
    looter = replace(looter, action=ActionRecord("loot", ActionTarget(TargetSort.CORPSE, BODY), since_tick=0, until_tick=5))
    state = _world(_body(goods), looter)
    result = BodyActionPhase.run(state, StateUpdate())
    assert result.rejections_delta.get(UNKNOWN_ITEM_REJECTION_KEY) == 1
    assert bool(result.entity_updates[9].resource_transfers) is offered

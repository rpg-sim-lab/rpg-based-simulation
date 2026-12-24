"""A body that decays leaves its coin and its items on the ground where it lay, once, and only when no loot or meal of that tick touched it (EXCH-02)."""
from __future__ import annotations

from collections import Counter

import pytest

from src.core.builder import V2EntityBuilder
from src.core.dirty import DirtySet
from src.core.state import AuthoritativeState, CorpseState, ItemStack
from src.core.treasury import total_coin
from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate, StateUpdate
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine.apply import ApplyPath
from src.engine.carcass import RAW_MEAT_ITEM
from src.engine.corpse_goods import leave_decayed_goods
from src.engine.phase_graph import PhaseDependencyGraph
from src.engine.pipeline import _resolve_death_transfers
from src.engine.pipeline_phases.resources import ResourceTransactionPhase
from src.engine.spatial_query import SpatialQueryService
from src.engine.world_dynamics import WorldDynamicsSystem
from src.systems.world_systems.generator import EntityGenerator

BODY, OTHER_BODY, LOOTER = 1000001, 1000002, 9
WHERE = (11.0, 10.0)


def _body(body_id=BODY, *, items=(("wood", 2), ("iron_ore", 3)), gold=7, decay_tick=5):
    return CorpseState(id=body_id, original_entity_id=body_id - 1000000, position=WHERE, items=[ItemStack(i, q) for i, q in items], decay_tick=decay_tick, gold=gold)


def _world(*bodies, tick=5):
    looter = V2EntityBuilder(LOOTER).kind("hero").location(*WHERE).combat(alive=True, hp=10).inventory(gold=0).build()
    return AuthoritativeState(tick=tick, seed=1, entities={LOOTER: looter}, corpses={b.id: b for b in bodies})


def _tick(state, *transfers):
    """One tick of the decay step, the given transfers of the looter, the resource transactions phase and the apply step -> (state after, update)."""
    update = WorldDynamicsSystem.resolve_dynamics(state, StateUpdate(), EntityGenerator(1))
    update = update.replace(entity_updates={LOOTER: EntityUpdate(entity_id=LOOTER, resource_transfers=list(transfers))})
    update = ResourceTransactionPhase.resolve(state, update, None, generator_for_state=EntityGenerator.for_state)
    return ApplyPath.apply_generation(state, update, next_tick=state.tick + 1), update


def _loot(body, *item_ids):
    return ResourceTransferIntent(source_id=body.id, source_kind="CORPSE", items_add=[s for s in body.items if s.item_id in item_ids])


def _goods(state):
    """(all coin, every item) of the world: on bodies, on the ground and in inventories."""
    held = Counter()
    for stacks in ([c.items for c in state.corpses.values()], [g.stack() for g in state.ground_items.values()], [e.inventory.items for e in state.entities.values()]):
        for stack in (s for part in stacks for s in part):
            held[stack.item_id] += stack.quantity
    return total_coin(state), +held


def test_a_decayed_body_leaves_every_item_and_its_coin_where_it_lay():
    before = _world(_body())
    after, _ = _tick(before)
    assert not after.corpses
    assert _goods(after) == _goods(before) == (7, Counter(wood=2, iron_ore=3))
    items = [g for g in after.ground_items.values() if g.item_id]
    assert {(g.item_id, g.quantity, g.position, g.source_entity_id, g.dropped_tick) for g in items} == {("wood", 2, WHERE, 1, 6), ("iron_ore", 3, WHERE, 1, 6)}
    assert after.next_item_instance_id == max(g.id for g in items) + 1


def test_a_body_looted_whole_on_its_decay_tick_leaves_nothing_and_no_coin_is_created():
    body = _body()
    before = _world(body)
    after, _ = _tick(before, _loot(body, "wood", "iron_ore"))
    assert _goods(after) == _goods(before)
    assert after.entities[LOOTER].inventory.gold == 7
    assert not after.corpses and not after.ground_items


def test_a_body_looted_in_part_on_its_decay_tick_leaves_only_the_rest_when_it_is_really_gone():
    body = _body()
    before = _world(body)
    after, _ = _tick(before, _loot(body, "wood"))
    assert _goods(after) == _goods(before)
    assert after.entities[LOOTER].inventory.gold == 7
    assert not after.ground_items and [(s.item_id, s.quantity) for s in after.corpses[BODY].items] == [("iron_ore", 3)]
    gone, _ = _tick(after)
    assert _goods(gone) == _goods(before) and not gone.corpses
    assert [(g.item_id, g.quantity, g.gold) for g in gone.ground_items.values()] == [("iron_ore", 3, 0)]  # the looter has the coin: no purse


def test_a_body_eaten_at_on_its_decay_tick_keeps_its_coin_and_items_until_it_is_really_gone():
    before = _world(_body(items=((RAW_MEAT_ITEM, 2), ("wood", 2))))
    meal = ResourceTransferIntent(source_id=BODY, source_kind="CORPSE_FOOD", items_remove=[ItemStack(RAW_MEAT_ITEM, 1)], transfer_kind="EAT")
    after, update = _tick(before, meal)
    assert [r.accepted for r in update.entity_updates[LOOTER].intent_results] == [True]
    assert not after.ground_items and after.corpses[BODY].gold == 7
    gone, _ = _tick(after)
    assert not gone.corpses and sorted((g.item_id, g.quantity, g.gold) for g in gone.ground_items.values()) == [("", 0, 7), ("wood", 2, 0)]


def test_a_refused_loot_does_not_keep_the_goods_from_the_ground():
    body = _body()
    before = _world(body)
    after, update = _tick(before, ResourceTransferIntent(source_id=999, source_kind="CORPSE", items_add=list(body.items)))
    assert [r.accepted for r in update.entity_updates[LOOTER].intent_results] == [False]
    assert _goods(after) == _goods(before) and len(after.ground_items) == 3


def test_raw_meat_leaves_through_its_decay_record_and_not_onto_the_ground():
    after, update = _tick(_world(_body(items=((RAW_MEAT_ITEM, 4), ("wood", 1)))))
    (event,) = [e for e in update.world_events_add if e.category == WorldEventCategory.MEAT_DECAYED]
    assert event.payload == {"quantity": 4.0, "cause": "decay"}
    assert sorted(g.item_id for g in after.ground_items.values()) == ["", "wood"]


def test_two_bodies_that_decay_on_one_tick_leave_goods_with_different_ids():
    before = _world(_body(), _body(OTHER_BODY))
    after, _ = _tick(before)
    assert _goods(after) == _goods(before) and len(after.ground_items) == 6


def test_the_coin_is_what_a_body_on_the_tile_can_take_first():
    after, _ = _tick(_world(_body()))
    assert SpatialQueryService.get_ground_item_at(after, WHERE).gold == 7


def test_settling_the_transfers_of_the_dead_does_not_leave_the_goods_a_second_time():
    state = _world(_body())
    _, update = _tick(state)
    unsettled = ResourceTransferIntent(source_id=999, source_kind="CORPSE", items_add=[ItemStack("wood", 1)])
    again = _resolve_death_transfers(state, update.replace(entity_updates={LOOTER: EntityUpdate(entity_id=LOOTER, resource_transfers=[unsettled])}))
    assert [r.accepted for r in again.entity_updates[LOOTER].intent_results] == [False], "the second settling must really have run"
    assert again.ground_items_add_or_update == update.ground_items_add_or_update


def test_a_body_before_its_decay_tick_leaves_nothing():
    state = _world(_body(decay_tick=50))
    update = StateUpdate()
    assert leave_decayed_goods(state, update) is update


@pytest.mark.parametrize("decay_tick, runs", [(5, True), (6, True), (7, False)])
def test_the_resource_phase_runs_on_a_decay_tick_even_when_nothing_else_happened(decay_tick, runs):
    state, clean = _world(_body(decay_tick=decay_tick)), StateUpdate(dirty_set=DirtySet())
    assert PhaseDependencyGraph.should_run_phase("resource_transactions", state, clean, None) is runs
    assert PhaseDependencyGraph.should_run_phase("quest_rewards", state, clean, None) is False

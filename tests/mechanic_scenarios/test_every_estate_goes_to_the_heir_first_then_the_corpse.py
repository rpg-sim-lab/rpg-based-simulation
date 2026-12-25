"""The heir takes the coin and what it has room for; the rest goes on the corpse, whatever the death (Bible ch05, EXCH-02). Real kernel, default flags.

A starved body is ruled dead one tick after hunger takes its last health; its corpse is made on that tick, after its estate is settled, so for one tick it lies dead with its goods and no corpse.
"""
from __future__ import annotations

import pickle
from collections import Counter
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, InventoryComponent
from src.core.treasury import total_coin
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem
from tests.helpers.entities import stack
from tests.helpers.own_yield import without_own_yield
from tests.helpers.scenario import run_scenario, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

FAR_AGE = 100_000
MEAT = "raw_meat"


def _body(i, kind="human", *, starving=False, hp=1, goods=(), gold=0, heir=None, slots=16, at=None, max_age=FAR_AGE):
    """A body of max_hp 6000 loses 1 health on every tick while starving, so ``hp`` is the number of ticks it has left."""
    body = (
        V2EntityBuilder(i).kind(kind).location(*(at or (40.0 * i, 5.0)))
        .biological(hunger=95.0 if starving else 0.0)
        .combat(hp=hp if starving else 6000, max_hp=6000)
        .lifecycle(active=True, age_ticks=0, max_age_ticks=max_age, heir_entity_id=heir)
        .build()
    )
    return replace(body, inventory=InventoryComponent(gold=gold, items=list(goods), max_slots=slots))


def _state(*bodies):
    return AuthoritativeState(tick=0, seed=42, entities={b.id: b for b in bodies})


def _run(state, ticks):
    """The state after each tick."""
    return list(run_scenario(state, ticks=ticks, observe=lambda _: None, trace=lambda s: s).trace)


def _goods(holder):
    return dict(sum((Counter({s.item_id: s.quantity}) for s in holder.items if s.item_id != MEAT), Counter()))


def _bag(state, body_id):
    inventory = state.entities[body_id].inventory
    return inventory.gold, _goods(inventory)


def _corpse(state, body_id):
    corpse = state.corpses[1000000 + body_id]
    return corpse.gold, _corpse_goods(state, corpse)


def _corpse_goods(state, corpse):
    held = without_own_yield(corpse.items, state.entities[corpse.original_entity_id])
    del held[MEAT]
    return dict(held)


def _world(state):
    """(coin, goods) over every bag, corpse and tile."""
    goods = Counter()
    for entity in state.entities.values():
        goods.update(_goods(entity.inventory))
    for corpse in state.corpses.values():
        goods.update(_corpse_goods(state, corpse))
    for tile in state.ground_items.values():
        goods.update(Counter(s.item_id for s in tile.stack()))
    return total_coin(state), dict(goods)


def _without_an_heir(state):
    body = state.entities[1]
    return replace(state, entities={**state.entities, 1: replace(body, lifecycle=replace(body.lifecycle, heir_entity_id=None))})


@pytest.mark.parametrize("kind", ("human", "wolf"))
def test_a_starved_body_leaves_its_heir_what_fits_and_the_rest_on_its_corpse(kind):
    """The arms differ only in whether the body names an heir."""
    runs = run_with_control(
        lambda: _state(_body(1, kind, starving=True, goods=[stack("wood", 20), stack("iron_ore", 3)], gold=7, heir=2), _body(2, kind, slots=1)),
        ticks=3, observe=lambda _: None, trace=lambda s: s,
        stage_treatment=lambda state: state, stage_control=_without_an_heir,
        check_setup=lambda state, arm: state.entities[1].lifecycle.heir_entity_id == (2 if arm == "treatment" else None),
    )
    start = runs.treatment.initial_state
    starved, ruled, later = runs.treatment.trace

    assert not starved.entities[1].combat.alive and starved.entities[1].lifecycle.death_record is None and not starved.corpses
    assert _bag(starved, 1) == (7, {"wood": 20, "iron_ore": 3})

    assert ruled.entities[1].lifecycle.death_reason == "STARVATION"
    assert _bag(ruled, 2) == (7, {"wood": 20})
    assert _corpse(ruled, 1) == (0, {"iron_ore": 3}) and _bag(ruled, 1) == (0, {})
    assert _world(start) == _world(starved) == _world(ruled) == _world(later)

    unheired = runs.control.trace[1]
    assert _corpse(unheired, 1) == (7, {"wood": 20, "iron_ore": 3}) and _bag(unheired, 2) == (0, {})
    assert _world(runs.control.initial_state) == _world(unheired) == _world(start)


def test_a_state_restored_between_starving_and_the_ruling_settles_the_estate_once():
    start = _state(_body(1, starving=True, goods=[stack("wood", 20)], gold=7, heir=2), _body(2))
    (starved,) = _run(start, 1)
    restored = pickle.loads(pickle.dumps(starved))
    ruled, later = _run(restored, 2)

    assert _bag(ruled, 2) == (7, {"wood": 20}) and _corpse(ruled, 1) == (0, {})
    assert list(later.corpses) == [1000001]
    assert _world(start) == _world(ruled) == _world(later)


def test_two_bodies_with_one_heir_share_its_room():
    start = _state(_body(1, starving=True, goods=[stack("wood", 20)], gold=2, heir=3),
                   _body(2, "wolf", starving=True, goods=[stack("iron_ore", 20)], gold=3, heir=3),
                   _body(3, slots=1))
    ruled = _run(start, 2)[-1]

    assert _bag(ruled, 3) == (5, {"wood": 20})
    assert _corpse(ruled, 1) == (0, {}) and _corpse(ruled, 2) == (0, {"iron_ore": 20})
    assert _world(start) == _world(ruled)


def test_two_starved_bodies_naming_each_other_keep_their_goods_on_their_own_corpses():
    start = _state(_body(1, starving=True, goods=[stack("wood", 2)], gold=2, heir=2), _body(2, starving=True, goods=[stack("iron_ore", 1)], gold=3, heir=1))
    ruled = _run(start, 2)[-1]

    assert _corpse(ruled, 1) == (2, {"wood": 2}) and _corpse(ruled, 2) == (3, {"iron_ore": 1})
    assert _world(start) == _world(ruled)


def test_an_heir_that_hunger_empties_on_the_ruling_tick_passes_the_estate_on():
    start = _state(_body(1, starving=True, goods=[stack("wood", 2)], gold=2, heir=2), _body(2, starving=True, hp=2, heir=3), _body(3))
    trace = _run(start, 3)

    assert _bag(trace[1], 2) == (2, {"wood": 2})
    assert _bag(trace[2], 3) == (2, {"wood": 2}) and _corpse(trace[2], 2) == (0, {})
    assert _world(start) == _world(trace[2])


def test_a_starved_body_at_maximum_age_on_the_ruling_tick_gets_one_corpse():
    start = _state(_body(1, starving=True, goods=[stack("wood", 2)], gold=2, max_age=1))
    ruled = _run(start, 2)[-1]

    assert ruled.entities[1].lifecycle.death_reason == "OLD_AGE"
    assert _corpse(ruled, 1) == (2, {"wood": 2}) and list(ruled.corpses) == [1000001]
    assert _world(start) == _world(ruled)


def test_a_body_that_fell_without_a_ruling_gets_no_second_corpse_when_it_is_ruled():
    start = _state(_body(1, goods=[stack("wood", 2)], gold=2, max_age=1))
    fallen = ApplyPath.apply_generation(start, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(alive_set=False))}), next_tick=1)
    assert _corpse(fallen, 1) == (2, {"wood": 2})
    aged = replace(fallen, entities={1: replace(fallen.entities[1], lifecycle=replace(fallen.entities[1].lifecycle, age_ticks=1))})
    ruled = ApplyPath.apply_generation(aged, LifecycleSystem.resolve_lifecycle(aged, StateUpdate()), next_tick=2)

    assert ruled.entities[1].lifecycle.death_reason == "OLD_AGE"
    assert ruled.corpses == fallen.corpses

"""A body that loots goods and puts them in its home storage on one tick keeps one copy of them, in the storage
(TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED; EXCH-02).

The loot is the game's own (a corpse whose loot action is one tick from done). Nothing in the game calls the home storage deposit, so the gift is staged:
`_with_deposit` adds the deposit intent to the body's update as the resource transactions phase starts, and the kernel resolves and applies it with the loot. Treatment:
the gift on the loot's tick. Control: the gift on the next tick (a second kernel run in which the body holds its act again).
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.state import CorpseState, InventoryComponent
from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate
from src.engine.economy import ResourceTransactionSystem
from tests.helpers.act_proposal_scenes import tuples, with_task
from tests.helpers.entities import stack
from tests.helpers.scenario import compile_world, run_scenario

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

CORPSE = 1000999
#: The act a body at a carcass holds (EAT_AT_CORPSE, tactical_rest.py); there is nothing on this corpse to eat.
ACT = {"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": CORPSE}
GOODS = [stack("wood", 3), stack("stone", 5)]
LOOTED = Counter({"wood": 3, "stone": 5})


def _scene(kind: str, dies: bool):
    """A body of `kind` at a corpse, one tick from looting it; `dies` adds an heir of its kind and ends the looter's life of old age on that tick."""
    state = compile_world("frontier_living_world")
    body, *others = (tuples(e) for e in state.entities.values() if e.kind == kind and e.navigation.lodged_in is None)
    tile = (float(int(body.navigation.position[0])), float(int(body.navigation.position[1])))
    body = replace(body, navigation=replace(body.navigation, position=tile, target=tile, path=[], lodged_in=None), inventory=InventoryComponent(),
                   action=ActionRecord("loot", ActionTarget(TargetSort.CORPSE, CORPSE), since_tick=state.tick, until_tick=state.tick))
    entities = {body.id: body}
    if dies:
        heir = replace(others[0], inventory=InventoryComponent())
        entities[body.id] = replace(body, lifecycle=replace(body.lifecycle, heir_entity_id=heir.id, age_ticks=body.lifecycle.max_age_ticks))
        entities[heir.id] = heir
    corpse = CorpseState(id=CORPSE, original_entity_id=999, position=tile, items=list(GOODS), decay_tick=10_000)
    return replace(state, entities=entities, corpses={CORPSE: corpse}), body.id


@contextmanager
def _with_deposit(body_id: int, tick: int, items):
    """Adds a home storage deposit of `items` to the body's update on `tick`."""
    resolve_all = ResourceTransactionSystem.resolve_all

    def staged(state, update):
        if state.tick != tick or not items:
            return resolve_all(state, update)
        deposit = ResourceTransferIntent(source_id="HOME_STORAGE", source_kind="HOME_STORAGE", items_remove=list(items), transfer_kind="DEPOSIT")
        own = update.entity_updates.get(body_id) or EntityUpdate(entity_id=body_id)
        return resolve_all(state, update.replace(entity_updates={**update.entity_updates, body_id: replace(own, resource_transfers=[*own.resource_transfers, deposit])}))

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ResourceTransactionSystem, "resolve_all", staticmethod(staged))
        yield


def _held(items) -> Counter:
    count: Counter = Counter()
    for s in items:
        if s.item_id in LOOTED:
            count[s.item_id] += s.quantity
    return count


def _world_goods(state) -> Counter:
    holders = [e.inventory.items for e in state.entities.values()] + [i.items for i in state.home_storage.values()] + [c.items for c in state.corpses.values()]
    return _held([s for items in holders for s in items])


def _run(kind: str, dies: bool, later: bool, given=GOODS):
    """(initial state, final state, body id). `later` runs the gift as a second tick."""
    state, body = _scene(kind, dies)
    with _with_deposit(body, state.tick, [] if later else given):
        first = run_scenario(state, ticks=1, observe=lambda s: body)
    final = first.final_state
    if later:
        def again(s):  # the body holds an act, or the idle body takes part in no phase
            return replace(s, entities={**s.entities, body: with_task(s.entities[body], dict(ACT))}) if body in s.entities else s

        with _with_deposit(body, final.tick, given):
            final = run_scenario(final, ticks=1, observe=lambda s: body, stage=again).final_state
    return first.initial_state, final, body


@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_looted_goods_given_away_on_the_same_tick_are_not_doubled(kind):
    for later in (False, True):
        initial, final, body = _run(kind, dies=False, later=later)
        assert CORPSE not in final.corpses, "the loot really happened"
        assert _held(final.home_storage[body].items) == LOOTED, "the deposit really happened"
        assert _held(final.entities[body].inventory.items) == Counter(), f"later={later}: the body kept a copy"
        assert _world_goods(final) == _world_goods(initial)


@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_a_body_that_dies_on_that_tick_leaves_only_what_it_did_not_give_away(kind):
    """It gives away the wood and dies of old age on the loot's tick: its heir and corpse get the stone and no wood, the wood is in its storage, and
    nothing is made. Control: the same death with no gift, where the wood is left too."""
    for given in ([stack("wood", 3)], []):
        initial, final, body = _run(kind, dies=True, later=False, given=given)
        assert body not in final.entities or not final.entities[body].combat.alive, "it really died"
        stored = _held(final.home_storage[body].items) if body in final.home_storage else Counter()
        assert stored == _held(given), "the gift happened only in the treatment"
        left = _world_goods(final) - stored
        assert left == LOOTED - stored, f"given={given}: what was not given away is left once"
        assert _world_goods(final) == _world_goods(initial)

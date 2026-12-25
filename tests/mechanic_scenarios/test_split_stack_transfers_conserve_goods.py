"""Several part-full stacks of one item move whole or not at all: a looter or an heir with too little room is refused and the goods stay with their owner or their body, and the world
gains and loses no wood or coin (TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED; TOWN-012/013, EXCH-02).

The goods are wood 7, 8 and 13 (28; a stack holds 20, so they need two slots) and 5 coin. In both scenes the treatment's bag has one free slot and the control's has room;
that is the only difference. Before the fix the room check counted the same free space once per stack, accepted the 28 and the apply step kept 20 and destroyed 8.

1. A human at a corpse with its loot channel one tick from done. The phase graph skips the interaction phase for a body with nothing to do, so the looter holds the act a
   body at a carcass holds (EAT_AT_CORPSE, tactical_rest.py); there is nothing on the corpse to eat, the act only makes the body take part in this tick's phases.
2. A goblin heir whose goblin benefactor dies of old age on the tick (INHERIT, lifecycle.py `_estate_transfers`). A death of old age leaves a corpse like any other, so a refused
   estate goes on it, beside the body's own meat.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

from src.core.state import CorpseState, InteractionComponent, InventoryComponent
from src.core.treasury import total_coin
from tests.helpers.act_proposal_scenes import tuples, with_task
from tests.helpers.entities import stack
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

CORPSE = 1000999
GOODS = [stack("wood", 7), stack("wood", 8), stack("wood", 13)]
COIN = 5
OWN = [stack("iron_ore", 1)]


def _bag(room: bool) -> InventoryComponent:
    """One free slot without room; the default sixteen with it."""
    return InventoryComponent(items=list(OWN)) if room else InventoryComponent(items=list(OWN), max_slots=2)


def _wood(state) -> int:
    holders = [e.inventory.items for e in state.entities.values()] + [b.inventory.items for b in state.buildings.values()] \
        + [i.items for i in state.home_storage.values()] + [c.items for c in state.chests.values()] + [c.items for c in state.corpses.values()] \
        + [g.stack() for g in state.ground_items.values()]
    return sum(s.quantity for items in holders for s in items if s.item_id == "wood")


def _goods(holder):
    """(stacks in order, coin) of a bag or a corpse: tuple and list stacks compare alike."""
    return [(s.item_id, s.quantity) for s in holder.items], holder.gold


def _corpse_goods(state):
    """(stacks, coin) on the one corpse, its own meat aside."""
    (corpse,) = state.corpses.values()
    return [(s.item_id, s.quantity) for s in corpse.items if s.item_id != "raw_meat"], corpse.gold


def _held(items) -> Counter:
    count: Counter = Counter()
    for s in items:
        count[s.item_id] += s.quantity
    return count


# ---- 1. a looter at a corpse ----

def _looter_scene():
    state = compile_world("frontier_living_world")
    body = tuples(next(e for e in state.entities.values() if e.kind == "human" and e.navigation.lodged_in is None))
    tile = (float(int(body.navigation.position[0])), float(int(body.navigation.position[1])))
    body = replace(body, navigation=replace(body.navigation, position=tile, target=tile, path=[], lodged_in=None),
                   interaction=InteractionComponent(target_node_id=CORPSE, progress=9, start_tick=0, kind="corpse"))
    body = with_task(body, {"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": CORPSE})
    corpse = CorpseState(id=CORPSE, original_entity_id=999, position=tile, items=list(GOODS), decay_tick=10_000, gold=COIN)
    return replace(state, entities={body.id: body}, corpses={CORPSE: corpse})


def _with_looter_bag(room: bool):
    return lambda state: replace(state, entities={i: replace(e, inventory=_bag(room)) for i, e in state.entities.items()})


def _check_looter(state, arm: Arm) -> bool:
    (body,) = state.entities.values()
    corpse = state.corpses[CORPSE]
    assert body.navigation.position == corpse.position == body.navigation.target, "the looter stands on the corpse"
    assert (body.interaction.target_node_id, body.interaction.progress) == (CORPSE, 9), "one tick from done"
    assert _held(corpse.items) == {"wood": 28} and len(corpse.items) == 3 and corpse.gold == COIN
    assert body.inventory.max_slots - len(body.inventory.items) == (15 if arm == "control" else 1), "one free slot in the treatment only"
    return True


def test_a_looter_with_one_free_slot_takes_none_of_three_part_full_stacks():
    run = run_with_control(_looter_scene, ticks=1, observe=lambda s: next(iter(s.entities)), stage_treatment=_with_looter_bag(False),
                           stage_control=_with_looter_bag(True), check_setup=_check_looter)
    looter = run.control.observed
    taken = run.control.final_state
    assert CORPSE not in taken.corpses and _held(taken.entities[looter].inventory.items) == {"iron_ore": 1, "wood": 28}, "the control must really loot the corpse"
    assert taken.entities[looter].inventory.gold == COIN
    for arm in (run.treatment, run.control):
        assert (_wood(arm.final_state), total_coin(arm.final_state)) == (_wood(arm.initial_state), total_coin(arm.initial_state))

    refused = run.treatment.final_state
    assert CORPSE in refused.corpses, "a refused loot leaves the corpse"
    assert _goods(refused.corpses[CORPSE]) == ([("wood", 7), ("wood", 8), ("wood", 13)], COIN)
    assert _goods(refused.entities[looter].inventory) == ([("iron_ore", 1)], 0)


# ---- 2. a goblin heir ----

def _heir_scene():
    """Two goblins only: the benefactor carries the goods and names the other its heir."""
    state = compile_world("frontier_living_world")
    dying, heir = (tuples(e) for e in [e for e in state.entities.values() if e.kind == "goblin"][:2])
    dying = replace(dying, inventory=InventoryComponent(gold=COIN, items=list(GOODS)), lifecycle=replace(dying.lifecycle, heir_entity_id=heir.id,
                    age_ticks=dying.lifecycle.max_age_ticks))
    return replace(state, entities={dying.id: dying, heir.id: replace(heir, biological=replace(heir.biological, hunger=0.0))})


def _pair(state):
    """(benefactor id, heir id)."""
    return next((i, e.lifecycle.heir_entity_id) for i, e in state.entities.items() if e.lifecycle.heir_entity_id is not None)


def _with_heir_bag(room: bool):
    def stage(state):
        _dying, heir = _pair(state)
        return replace(state, entities={**state.entities, heir: replace(state.entities[heir], inventory=_bag(room))})
    return stage


def _check_heir(state, arm: Arm) -> bool:
    dying, heir = _pair(state)
    assert len(state.entities) == 2 and state.entities[dying].kind == state.entities[heir].kind == "goblin"
    assert state.entities[dying].lifecycle.age_ticks >= state.entities[dying].lifecycle.max_age_ticks, "the benefactor dies on this tick"
    assert state.entities[dying].inventory.items == GOODS and state.entities[dying].inventory.gold == COIN
    bag = state.entities[heir].inventory
    assert bag.max_slots - len(bag.items) == (15 if arm == "control" else 1), "one free slot in the treatment only"
    return True


def test_an_heir_with_one_free_slot_inherits_the_coin_and_one_stack_of_three_part_full_stacks():
    run = run_with_control(_heir_scene, ticks=1, observe=_pair, stage_treatment=_with_heir_bag(False), stage_control=_with_heir_bag(True),
                           check_setup=_check_heir)
    dying, heir = run.control.observed
    for arm in (run.treatment, run.control):
        assert not arm.final_state.entities[dying].lifecycle.active, "the benefactor must die in both arms"
        (corpse,) = arm.final_state.corpses.values()
        assert any(s.item_id == "raw_meat" for s in corpse.items), "the meat is the body's own"
        assert (_wood(arm.final_state), total_coin(arm.final_state)) == (_wood(arm.initial_state), total_coin(arm.initial_state))

    rich = run.control.final_state.entities
    assert _held(rich[heir].inventory.items) == {"iron_ore": 1, "wood": 28} and rich[heir].inventory.gold == COIN, "the control heir must really inherit"
    assert not rich[dying].inventory.items and rich[dying].inventory.gold == 0

    left = run.treatment.final_state.entities
    assert _goods(left[heir].inventory) == ([("iron_ore", 1), ("wood", 20)], COIN)
    assert _goods(left[dying].inventory) == ([], 0)
    assert _corpse_goods(run.treatment.final_state) == ([("wood", 8)], 0), "what the heir cannot take stays with the body"
    assert _corpse_goods(run.control.final_state) == ([], 0)

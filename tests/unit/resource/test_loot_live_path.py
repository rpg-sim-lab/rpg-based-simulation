"""Looting proven on the live path: a request goes through ``AuthoritativeApplyPipeline.refine``
(which runs ``BodyActionPhase.run``) and ``ApplyPath.apply_generation``.

Replaces the proof that ran the retired ``LootSystem`` (TOWN-009, TOWN-076).
"""
from dataclasses import replace

import pytest

from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, CorpseState, GroundItemState, ItemStack
from src.core.treasury import total_coin
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.engine.pipeline_phases.body_actions import BodyActionPhase

REQUIRED_TICKS = 10


def _hero():
    return V2EntityBuilder(1).kind("hero").location(0, 0).build()


def _asking(state, target_id):
    """``state`` with the hero's task asking for ``target_id``."""
    hero = state.entities[1]
    task = replace(hero.task, work_kind="ENTITY_ACT", payload={"action": "INTERACT", "target_id": target_id})
    return replace(state, entities={1: replace(hero, task=task)})


def _ticks(state, ticks):
    for _ in range(ticks):
        refined = AuthoritativeApplyPipeline.refine(state, StateUpdate())
        state = ApplyPath.apply_generation(state, refined, next_tick=state.tick + 1)
        yield refined, state


@pytest.mark.v2_contract
def test_ground_item_is_picked_up_after_its_ticks():
    state = AuthoritativeState(tick=1, seed=42, entities={1: _hero()},
                               ground_items={101: GroundItemState(id=101, item_id="iron_ore", quantity=5, position=(0, 1))})
    steps = _ticks(_asking(state, 101), REQUIRED_TICKS)
    for _ in range(REQUIRED_TICKS - 1):
        refined, state = next(steps)
        assert not refined.ground_items_remove
        assert 101 in state.ground_items
        assert not state.entities[1].inventory.items
        assert state.entities[1].action.target == ActionTarget(TargetSort.GROUND_ITEM, 101)
    refined, state = next(steps)
    assert 101 in refined.ground_items_remove
    assert 101 not in state.ground_items
    assert any(s.item_id == "iron_ore" and s.quantity == 5 for s in state.entities[1].inventory.items)
    assert state.entities[1].action is None


@pytest.mark.v2_contract
def test_corpse_loot_completion_transfers_all_item_stacks():
    corpse = CorpseState(id=301, original_entity_id=999, position=(0, 1),
                         items=[ItemStack("iron_ore", 3), ItemStack("wood", 2)], decay_tick=1000)
    state = AuthoritativeState(tick=1, seed=42, entities={1: _hero()}, corpses={301: corpse})
    steps = _ticks(_asking(state, 301), REQUIRED_TICKS)
    for _ in range(REQUIRED_TICKS - 1):
        refined, state = next(steps)
        assert not refined.corpses_remove
        assert 301 in state.corpses
    refined, state = next(steps)
    assert 301 in refined.corpses_remove and 301 not in state.corpses
    held = {s.item_id: s.quantity for s in state.entities[1].inventory.items}
    assert held == {"iron_ore": 3, "wood": 2}


@pytest.mark.v2_contract
@pytest.mark.parametrize("kind", [TargetSort.GROUND_ITEM, TargetSort.CORPSE])
def test_looting_is_interrupted_by_movement(kind):
    """A body that moved this tick stops; the target stays put and nothing is granted.

    Called on the action step itself: movement routing, which sets ``moved_this_tick`` on the live path, runs before it.
    """
    ground = {101: GroundItemState(id=101, item_id="iron_ore", quantity=5, position=(0, 1))} if kind is TargetSort.GROUND_ITEM else {}
    corpses = {101: CorpseState(id=101, original_entity_id=999, position=(0, 1), items=[ItemStack("iron_ore", 5)], decay_tick=1000)} if kind is TargetSort.CORPSE else {}
    record = ActionRecord("loot", ActionTarget(kind, 101), since_tick=0, until_tick=9)
    state = AuthoritativeState(tick=3, seed=42, entities={1: replace(_hero(), action=record)}, ground_items=ground, corpses=corpses)
    moved = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, new_position=(3, 3), moved_this_tick=True)})

    after = BodyActionPhase.run(state, moved)

    assert after.entity_updates[1].action.clear_reason is ActionClearReason.OUT_OF_REACH
    assert after.entity_updates[1].resource_transfers == []
    assert after.rejections_delta == {"INTERACTION_RESET": 1}


@pytest.mark.v2_contract
def test_looting_stops_when_the_target_is_gone():
    record = ActionRecord("loot", ActionTarget(TargetSort.GROUND_ITEM, 999), since_tick=0, until_tick=9)
    state = AuthoritativeState(tick=3, seed=42, entities={1: replace(_hero(), action=record)})

    refined, state = next(_ticks(state, 1))

    assert refined.entity_updates[1].action.clear_reason is ActionClearReason.TARGET_GONE
    assert state.entities[1].action is None


@pytest.mark.v2_contract
def test_looting_a_purse_on_the_ground_grants_its_coin_and_no_item():
    """A purse that fell from a body (EXCH-02, ruling 61) is looted like any ground stack: its coin goes to the looter's purse."""
    purse = GroundItemState(id=101, item_id="", quantity=0, position=(0, 1), gold=7, source_entity_id=9, dropped_tick=3)
    state = AuthoritativeState(tick=1, seed=42, entities={1: _hero()}, ground_items={101: purse})
    before = total_coin(state)
    for _, state in _ticks(_asking(state, 101), REQUIRED_TICKS):
        pass
    assert 101 not in state.ground_items
    assert state.entities[1].inventory.gold == 7 and not state.entities[1].inventory.items
    assert total_coin(state) == before

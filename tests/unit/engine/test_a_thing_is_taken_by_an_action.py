"""Picking up, looting and opening a chest run on the action record (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING, step 3a)."""
from __future__ import annotations

from dataclasses import replace

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ChestState, CorpseState, ItemStack
from src.core.updates import StateUpdate
from src.engine.pipeline_phases.body_actions import BodyActionPhase

TILE = (3.0, 3.0)
THING = 90001


def _taker(eid: int, sort: TargetSort, until: int = 5):
    body = V2EntityBuilder(eid).kind("human").location(*TILE).build()
    return replace(body, action=ActionRecord("loot", ActionTarget(sort, THING), since_tick=0, until_tick=until))


def _chest(cooldown: int = 0) -> ChestState:
    return ChestState(id=THING, position=TILE, items=[ItemStack("iron_ore", 1)], respawn_tick=40, cooldown_remaining=cooldown)


def test_a_chest_gives_its_goods_to_one_body_and_shuts() -> None:
    state = AuthoritativeState(tick=5, seed=1, entities={i: _taker(i, TargetSort.CHEST) for i in (1, 2)}, chests={THING: _chest()})

    after = BodyActionPhase.run(state, StateUpdate())

    assert [(t.source_kind, t.source_id) for t in after.entity_updates[1].resource_transfers] == [("CHEST", THING)]
    assert after.entity_updates[1].action.clear_reason is ActionClearReason.FINISHED
    assert not after.entity_updates[2].resource_transfers and after.entity_updates[2].action.clear_reason is ActionClearReason.TARGET_GONE
    assert (after.chest_updates[THING].items_set, after.chest_updates[THING].cooldown_set) == ([], 40)


def test_a_shut_chest_stops_the_action() -> None:
    state = AuthoritativeState(tick=2, seed=1, entities={1: _taker(1, TargetSort.CHEST)}, chests={THING: _chest(cooldown=3)})

    assert BodyActionPhase.run(state, StateUpdate()).entity_updates[1].action.clear_reason is ActionClearReason.TARGET_GONE


def test_a_corpse_another_body_emptied_stops_with_nothing_gained() -> None:
    empty = CorpseState(id=THING, original_entity_id=99, position=TILE, items=[], decay_tick=1000, gold=0)
    for corpses in ({THING: empty}, {}):
        state = AuthoritativeState(tick=5, seed=1, entities={1: _taker(1, TargetSort.CORPSE)}, corpses=corpses)

        staged = BodyActionPhase.run(state, StateUpdate()).entity_updates[1]

        assert staged.action.clear_reason is ActionClearReason.TARGET_GONE and not staged.resource_transfers

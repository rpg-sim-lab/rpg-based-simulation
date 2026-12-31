"""A body an earlier phase of the tick killed completes no harvest, pickup or looting (Bible ch02, A Kill Is Final Within The Tick)."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.core.action_record import ActionClearReason, ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ChestState, CorpseState, GroundItemState, InteractionComponent, ItemStack, ResourceNodeState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, InteractionUpdate, StateUpdate
from src.engine.interaction import InteractionSystem
from src.engine.pipeline_phases.body_actions import BodyActionPhase

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

BODY, TARGET = 1, 10
HP = 4  # a hit this small is under the damage that interrupts an interaction (5% of 100)
ORE = [ItemStack("iron_ore", 1)]
# The four things a body can take from, each holding one ore: what the transfer calls it, and the world that has only it.
TARGETS: dict[str, dict[str, Any]] = {
    "GROUND_ITEM": {"ground_items": {TARGET: GroundItemState(id=TARGET, item_id="iron_ore", quantity=1, position=(0.0, 0.0))}},
    "CORPSE": {"corpses": {TARGET: CorpseState(id=TARGET, original_entity_id=99, position=(0.0, 0.0), items=ORE, decay_tick=100)}},
    "CHEST": {"chests": {TARGET: ChestState(id=TARGET, position=(0.0, 0.0), items=ORE)}},
}


def _hit(damage: int) -> CombatUpdate:
    return CombatUpdate(hp_delta=-damage, damage_taken=damage)


def _last_stroke(target: str, damage: int) -> StateUpdate:
    """The tick that would complete the body's work on ``target``, with a hit of ``damage`` already landed on it this tick."""
    body = V2EntityBuilder(BODY).kind("human").location(0.0, 0.0).combat(hp=HP, max_hp=100, alive=True).lifecycle(active=True).build()
    body = replace(body, interaction=InteractionComponent(progress=9, target_node_id=TARGET))
    state = AuthoritativeState(tick=1, seed=42, entities={BODY: body}, **TARGETS[target])
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, combat=_hit(damage), interaction=InteractionUpdate(progress_delta=1.0))})
    return InteractionSystem.enforce(state, update)


@pytest.mark.parametrize("damage, finished", [(HP, False), (HP - 1, True)])
def test_on_a_node_the_action_step_gives_a_killed_body_nothing(damage: int, finished: bool) -> None:
    body = V2EntityBuilder(BODY).kind("human").location(0.0, 0.0).combat(hp=HP, max_hp=100, alive=True).lifecycle(active=True).build()
    body = replace(body, action=ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, TARGET), since_tick=0, until_tick=1))
    node = ResourceNodeState(id=TARGET, kind="ORE", position=(0, 0), yields_item="iron_ore", remaining_charges=5, max_charges=5, required_ticks=10)
    state = AuthoritativeState(tick=1, seed=42, entities={BODY: body}, resource_nodes={TARGET: node})

    turn = BodyActionPhase.run(state, StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, combat=_hit(damage))})).entity_updates[BODY]

    assert turn.action.clear_reason is (ActionClearReason.FINISHED if finished else ActionClearReason.DIED)
    assert bool(turn.resource_transfers) is finished


@pytest.mark.parametrize("target", TARGETS)
def test_a_body_killed_this_tick_takes_nothing_and_nothing_is_refused(target: str) -> None:
    after = _last_stroke(target, HP)
    assert after.entity_updates[BODY].interaction == InteractionUpdate(reset=True)
    assert after.entity_updates[BODY].resource_transfers == []
    assert after.chest_updates == {}, "the chest keeps its goods"
    assert after.rejections_delta == {}


@pytest.mark.parametrize("target", TARGETS)
def test_a_body_that_survives_the_same_hit_by_one_point_takes_it(target: str) -> None:
    after = _last_stroke(target, HP - 1)
    (taken,) = after.entity_updates[BODY].resource_transfers
    assert (taken.source_kind, taken.source_id, taken.items_add) == (target, TARGET, ORE)
    assert set(after.chest_updates) == ({TARGET} if target == "CHEST" else set())

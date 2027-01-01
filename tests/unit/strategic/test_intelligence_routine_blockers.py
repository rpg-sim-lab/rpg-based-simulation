"""The strategic pass writes no town walk for a body that carries goods and has no goal
(TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN)."""
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.engine.cadence import SystemCadence
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem


def test_the_routine_pass_writes_no_walk_for_a_loaded_body_with_town_tiles_in_reach():
    """`strategic_intelligence=10` at tick 5 skips goal scoring for entity 1; `concern_evaluation` stays at 1, so the routine pass runs its full body."""
    entity = (V2EntityBuilder(1).kind("hero").location(70.0, 70.0).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True)
              .inventory(items=[ItemStack(item_id="iron_ore", quantity=1)]).build())
    state = AuthoritativeState(tick=5, seed=1, entities={1: entity}, town_tiles={(10, 10), (60, 60)}, town_center=(10.0, 10.0))

    update = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(), SystemCadence(strategic_intelligence=10)).entity_updates.get(1)

    assert update is None or (update.navigation is None and update.task is None), update


@pytest.mark.parametrize("tick", [240, 260])
def test_a_gatherer_that_carries_an_item_keeps_its_progress_over_a_twentieth_tick(tick):
    """TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM."""
    entity = (V2EntityBuilder(1).kind("hero").location(70.0, 70.0).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True)
              .inventory(items=[ItemStack(item_id="iron_ore", quantity=1)]).build())
    entity = replace(entity, action=ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, 7), since_tick=tick - 1, until_tick=tick + 8))
    state = AuthoritativeState(tick=tick, seed=1, entities={1: entity}, town_tiles={(10, 10)}, town_center=(10.0, 10.0))

    update = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate()).entity_updates.get(1)

    assert update is None or update.task is None, update  # no stop is asked of the running action

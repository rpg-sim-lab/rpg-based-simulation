"""TCK-20261014-SOME-MOVE-STEPS-LOSE-THEIR-STEP-TIME-BETWEEN-RESOLVE-MOVE-AND-APPLY (divergence 2.126 residual).

The strategic pass once sent a loaded entity back to town by REGROUP over the move update of the same tick. That walk is removed
(TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN): the move update of a loaded walker now passes through the pass untouched.
"""
from __future__ import annotations

from src.core.builder import V2EntityBuilder
from src.core.inventory import ItemStack
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine.cadence import SystemCadence
from src.systems.strategic import StrategicIntelligenceSystem


def _loaded_walker():
    return V2EntityBuilder(1).kind("worker").location(10.0, 10.0).inventory(items=[ItemStack(item_id="wood", quantity=1)]).build()


def _pass(move_nav):
    state = AuthoritativeState(tick=5, seed=1, entities={1: _loaded_walker()}, town_center=(50.0, 50.0))
    move = EntityUpdate(entity_id=1, new_position=(11.0, 10.0), moved_this_tick=True, navigation=move_nav)
    cadence = SystemCadence(strategic_intelligence=1000, concern_evaluation=1000)
    result = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(entity_updates={1: move}), cadence=cadence)
    return result.entity_updates[1]


def test_the_move_of_a_loaded_walker_passes_through_with_its_step_time():
    given = NavigationUpdate(step_ready_tick_set=7.0, moved_recently_set=True, region_id_set="r1", last_position_set=(10.0, 10.0))
    assert _pass(given).navigation == given


def test_a_loaded_walker_with_no_navigation_update_is_given_none():
    update = _pass(None)
    assert update.navigation is None and update.interaction is None

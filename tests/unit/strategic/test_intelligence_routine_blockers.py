"""The strategic pass writes no town walk for a body that carries goods and has no goal
(TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN)."""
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

    assert update is None or (update.navigation is None and update.interaction is None), update

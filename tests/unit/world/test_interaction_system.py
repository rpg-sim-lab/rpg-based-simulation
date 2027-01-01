"""
Gathering laws through the full refinement.
- RPG-0027: harvesting_channeling_success
- RPG-0028: interaction_interrupted_by_movement
- RPG-0029: interaction_inventory_pressure
- RPG-0030: interaction_resource_exhaustion
- RPG-0032: interaction_range_enforcement
- RPG-1678: interaction_determinism_contract
"""
from dataclasses import replace

from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ItemStack, ResourceNodeState
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine.pipeline import AuthoritativeApplyPipeline


def _state(*, until: int = 10, **inventory) -> AuthoritativeState:
    """Body 10 gathering node 1, its last working tick ``until``; the state is at tick 10."""
    node = ResourceNodeState(id=1, kind="herb", position=(0, 0), yields_item="herb", remaining_charges=3, max_charges=3, required_ticks=3)
    builder = V2EntityBuilder(10).kind("human").location(0.0, 0.0).combat(readiness=100.0)
    if inventory:
        builder.inventory(**inventory)
    entity = replace(builder.build(), action=ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, 1), since_tick=8, until_tick=until))
    return AuthoritativeState(tick=10, seed=42, entities={10: entity}, resource_nodes={1: node})


def test_interaction_channeling_success():
    refined = AuthoritativeApplyPipeline.refine(_state(), StateUpdate())

    ent_upd = refined.entity_updates[10]
    assert ent_upd.action.clear_reason is ActionClearReason.FINISHED
    assert any(stack.item_id == "herb" for stack in ent_upd.inventory.items_add)
    assert refined.node_updates[1].charges_delta == -1


def test_interaction_interrupted_by_movement():
    update = StateUpdate(entity_updates={10: EntityUpdate(entity_id=10, navigation=NavigationUpdate(target_set=(5.0, 5.0)), new_position=(3.0, 3.0),
                                                          moved_this_tick=True)})

    ent_upd = AuthoritativeApplyPipeline.refine(_state(), update).entity_updates[10]

    assert ent_upd.action.clear_reason is ActionClearReason.OUT_OF_REACH
    assert ent_upd.inventory is None  # No item awarded


def test_interaction_inventory_pressure():
    refined = AuthoritativeApplyPipeline.refine(_state(max_slots=1, items=[ItemStack("iron_ore", 1)]), StateUpdate())

    ent_upd = refined.entity_updates[10]
    assert ent_upd.action.clear_reason is ActionClearReason.BAG_FULL
    assert ent_upd.inventory is None

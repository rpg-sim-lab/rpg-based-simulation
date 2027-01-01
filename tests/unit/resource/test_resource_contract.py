import pytest
from dataclasses import replace
from typing import Dict, Any

from src.core.action_record import ActionClearReason, ActionRecord, ActionTarget, TargetSort
from src.core.state import AuthoritativeState, ResourceNodeState, InventoryComponent, ItemStack
from src.core.updates import StateUpdate, EntityUpdate
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.core.builder import V2EntityBuilder

def _gathering(*, charges: int = 5, inventory: InventoryComponent | None = None, refine=AuthoritativeApplyPipeline.refine, **entity_update):
    """The body update of the last tick of a gathering on node 500 (the body stands on it)."""
    builder = V2EntityBuilder(1).kind("human").location(1.0, 1.0).combat(readiness=100.0)
    if inventory is not None:
        builder.replace_inventory(inventory)
    actor = replace(builder.build(), action=ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, 500), since_tick=0, until_tick=1))
    node = ResourceNodeState(
        id=500, kind="WOOD", position=(1.0, 1.0), yields_item="wood",
        remaining_charges=charges, max_charges=5, required_ticks=2
    )
    state = AuthoritativeState(tick=1, seed=42, entities={1: actor}, resource_nodes={500: node})
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, **entity_update)} if entity_update else {})
    return refine(state, update).entity_updates[1]


def test_law_of_capacity_enforcement():
    """Law of Capacity: the work stops and gives nothing if slots are full."""
    e_upd = _gathering(inventory=InventoryComponent(max_slots=1, items=[ItemStack("stone", 1)]))

    assert e_upd.action.clear_reason is ActionClearReason.BAG_FULL
    assert e_upd.inventory is None  # Should NOT have InventoryUpdate for success


def test_law_of_weight_enforcement():
    """Law of Weight: the work stops if the weight would be exceeded."""
    e_upd = _gathering(inventory=InventoryComponent(max_weight=1.5, items=[ItemStack("wood", 1)]))  # wood weighs 1.0

    assert e_upd.action.clear_reason is ActionClearReason.BAG_FULL
    assert e_upd.inventory is None


def test_law_of_proximity_reset_on_move():
    """Law of Proximity: a body that moved in the last working tick gets nothing, the stop comes before the end. Run on the action step alone: the whole
    pipeline removes a movement written into its input (the trust boundary), only its own movement phases may set it."""
    e_upd = _gathering(moved_this_tick=True, refine=BodyActionPhase.run)

    assert e_upd.action.clear_reason is ActionClearReason.OUT_OF_REACH and not e_upd.resource_transfers


def test_law_of_availability_node_depleted():
    """Law of Availability: the work stops if the node is depleted."""
    e_upd = _gathering(charges=0)

    assert e_upd.action.clear_reason is ActionClearReason.TARGET_GONE


# ─── TCK-20260619-E21A-NODE-SCHEMA: Schema extension tests ───────────────────

def test_resource_node_regen_rate_field_exists():
    """AC1: ResourceNodeState accepts regen_rate_per_tick kwarg."""
    node = ResourceNodeState(
        id=1, kind="IRON", position=(0, 0), yields_item="iron_ore",
        remaining_charges=3, max_charges=5, required_ticks=10,
        regen_rate_per_tick=2,
    )
    assert node.regen_rate_per_tick == 2


def test_resource_node_regen_rate_in_canonical_dict():
    """AC2: to_canonical_dict() includes regen_rate_per_tick with correct value."""
    node = ResourceNodeState(
        id=1, kind="IRON", position=(0, 0), yields_item="iron_ore",
        remaining_charges=3, max_charges=5, required_ticks=10,
        regen_rate_per_tick=2,
    )
    d = node.to_canonical_dict()
    assert "regen_rate_per_tick" in d
    assert d["regen_rate_per_tick"] == 2


def test_resource_node_regen_rate_default_zero():
    """AC3: regen_rate_per_tick defaults to 0 — no behavior change for existing callers."""
    node = ResourceNodeState(
        id=2, kind="WOOD", position=(1, 1), yields_item="wood",
        remaining_charges=5, max_charges=5, required_ticks=5,
    )
    assert node.regen_rate_per_tick == 0
    d = node.to_canonical_dict()
    assert d["regen_rate_per_tick"] == 0


def test_world_event_category_resource_recovered():
    """AC4: WorldEventCategory.RESOURCE_RECOVERED is accessible and equals its string value."""
    from src.domains.world_emergence.schema import WorldEventCategory
    assert WorldEventCategory.RESOURCE_RECOVERED == "RESOURCE_RECOVERED"

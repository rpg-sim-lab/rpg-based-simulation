import pytest
from dataclasses import replace
from src.core.state import (
    AuthoritativeState, EntityState, InteractionComponent, InventoryComponent, 
    GroundItemState, CorpseState, ItemStack, IdentityComponent, EntityRole,
    NavigationComponent, CombatComponent
)
from src.core.updates import StateUpdate
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.core.movement_modes import MovementMode
from src.core.items import ItemRegistry
from src.core.builder import V2EntityBuilder

def test_ground_item_pickup_parity():
    """The last tick of picking up a ground item gives it."""
    state = AuthoritativeState(tick=1, seed=42)
    entity = (V2EntityBuilder(1)
              .location(0.0, 0.0)
              .combat(readiness=100.0)
              .build())
    entity = replace(entity, action=ActionRecord("pick_up", ActionTarget(TargetSort.GROUND_ITEM, 100), since_tick=0, until_tick=1))
    state = replace(state, entities={1: entity})

    ground_item = GroundItemState(id=100, item_id="iron_ore", quantity=1, position=(0.0, 0.0))
    state = replace(state, ground_items={100: ground_item})

    refined_update = AuthoritativeApplyPipeline.refine(state, StateUpdate())

    ent_upd = refined_update.entity_updates[1]
    assert ent_upd.inventory is not None
    assert len(ent_upd.inventory.items_add) == 1
    assert ent_upd.inventory.items_add[0].item_id == "iron_ore"
    assert 100 in refined_update.ground_items_remove

def test_corpse_looting_parity():
    """The last tick of looting a corpse gives what it holds."""
    state = AuthoritativeState(tick=1, seed=42)
    entity = (V2EntityBuilder(1)
              .location(1.0, 1.0)
              .combat(readiness=100.0)
              .build())
    entity = replace(entity, action=ActionRecord("loot", ActionTarget(TargetSort.CORPSE, 200), since_tick=0, until_tick=1))
    state = replace(state, entities={1: entity})
    
    corpse = CorpseState(
        id=200, items=[ItemStack("iron_ore", 20)], position=(1.0, 1.0),
        original_entity_id=999, decay_tick=100
    )
    state = replace(state, corpses={200: corpse})

    refined_update = AuthoritativeApplyPipeline.refine(state, StateUpdate())

    ent_upd = refined_update.entity_updates[1]
    assert ent_upd.inventory is not None
    assert len(ent_upd.inventory.items_add) == 1
    assert ent_upd.inventory.items_add[0].item_id == "iron_ore"
    assert 200 in refined_update.corpses_remove

def test_movement_sidestepping_parity():
    """Verify that MovementSystem can sidestep blocked tiles."""
    from src.engine.movement import MovementSystem
    state = AuthoritativeState(tick=1, seed=42)
    
    # Mover at (0,0), Target at (1,0)
    mover = V2EntityBuilder(1).location(0.0, 0.0).combat(readiness=100.0).build()
    state = replace(state, entities={**state.entities, 1: mover})
    
    # Blocker at (1,0)
    blocker = V2EntityBuilder(2).location(1.0, 0.0).combat(readiness=100.0).build()
    state = replace(state, entities={**state.entities, 2: blocker})
    
    # Call resolve_move
    updates = MovementSystem.resolve_move(state, mover, (1.0, 0.0))
    
    # Should sidestep to (0,1) or (0,-1)
    new_pos = updates[1].new_position
    assert new_pos in [(0.0, 1.0), (0.0, -1.0)]

def test_movement_yielding_parity():
    """Verify that a body under 30% hp can force a healthier one to yield."""
    from src.engine.movement import MovementSystem
    state = AuthoritativeState(tick=1, seed=42)
    
    # Mover under 30% hp (higher priority) at (0,0), target at (1,0)
    mover = (V2EntityBuilder(1)
             .location(0.0, 0.0)
             .combat(hp=20, max_hp=100, readiness=100.0)
             .build())
    state = replace(state, entities={**state.entities, 1: mover})
    
    # Healthy occupant (lower priority) at (1,0)
    occupant = (V2EntityBuilder(2)
                .location(1.0, 0.0)
                .combat(readiness=100.0)
                .build())
    state = replace(state, entities={**state.entities, 2: occupant})
    
    # BLOCK sidestepping tiles to force yielding
    state.terrain[(0, 1)] = "WALL"
    state.terrain[(0, -1)] = "WALL"
    
    # Call resolve_move
    updates = MovementSystem.resolve_move(state, mover, (1.0, 0.0))
    
    # The mover should take (1,0)
    assert updates[1].new_position == (1.0, 0.0)
    # The occupant should have a new position (yielded)
    assert 2 in updates
    assert updates[2].new_position != (1.0, 0.0)
    assert updates[2].navigation.failure_reason is None and updates[2].navigation.failure_reason_clear is True  # a yield is a move: the clear, no code (2.214)

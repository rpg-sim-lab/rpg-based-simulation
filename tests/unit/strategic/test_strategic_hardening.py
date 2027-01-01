# Compliance IDs: STRAT-221, STRAT-222, STRAT-223, STRAT-224
import pytest
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState, AttributeComponent, InventoryComponent, ItemStack, ResourceNodeState
from src.core.updates import StateUpdate, EntityUpdate, ResourceTransferIntent, CombatUpdate, StrategicUpdate
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.systems.strategic import StrategicIntelligenceSystem
from src.core.strategic import StrategicComponent, CognitionProfile, LeadState, ConcernState
from src.core.enums import ReasonCode

def test_interaction_interrupted_by_damage():
    # A body picking up a ground item: a hit stops the action by the row's numbers
    from dataclasses import replace
    ent = (V2EntityBuilder(1)
        .kind("hero")
        .location(0, 0)
        .build())
    ent = replace(ent, action=ActionRecord("pick_up", ActionTarget(TargetSort.GROUND_ITEM, 100), since_tick=5, until_tick=14))

    from src.core.models.world_records import GroundItemState
    item = GroundItemState(id=100, item_id="iron_ore", quantity=1, position=(0.0, 0.0))
    state = AuthoritativeState(tick=10, seed=42, entities={1: ent}, ground_items={100: item})

    def _cleared(damage: int) -> bool:
        upd = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(damage_taken=damage))})
        change = BodyActionPhase.run(state, upd).entity_updates[1].action
        return change is not None and change.clear

    assert not _cleared(0)
    assert not _cleared(2)  # < 5% of 100 HP: the work goes on
    assert _cleared(10)

def test_strategic_bandwidth_leads():
    # Setup entity with max_leads = 2
    ent = (V2EntityBuilder(1)
        .kind("hero")
        .location(0, 0)
        .cognition(max_leads=2, max_concerns=10)
        .build())
    
    # Generate 5 leads
    leads = [LeadState(id=f"L{i}", kind="location", subject=f"S{i}") for i in range(5)]
    
    # Test bandwidth enforcement
    from src.systems.strategic_systems.detour import DetourSuggestionSystem
    strat_upd = StrategicUpdate(leads_add_or_update=leads)
    refined = DetourSuggestionSystem.enforce_bandwidth(ent, 10)
    
    # Actually, we need to apply the leads first or pass them to enforce_bandwidth if it supported it
    # But current enforce_bandwidth checks existing leads in entity.strategic
    ent = replace_leads(ent, leads)
    refined = DetourSuggestionSystem.enforce_bandwidth(ent, 10)
    assert len(refined.leads_remove) == 3 # 5 - 2 = 3
def replace_leads(ent, leads):
    from dataclasses import replace
    new_strat = replace(ent.strategic, leads={l.id: l for l in leads})
    return replace(ent, strategic=new_strat)

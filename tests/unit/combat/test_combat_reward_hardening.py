import pytest
from dataclasses import replace
from src.core.state import AuthoritativeState, EntityState, IdentityComponent, CombatComponent, ResourceNodeState, ItemStack, StrategicComponent, InventoryComponent, StaminaComponent, BiologicalComponent, LifecycleComponent, AptitudeComponent, SocialComponent, NavigationComponent, PersonalityComponent, TaskComponent
from src.core.enums import EntityRole, Faction
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.engine.apply import ApplyPath
from src.core.updates import StateUpdate, EntityUpdate, ResourceTransferIntent, NavigationUpdate, TaskUpdate
from src.core.builder import V2EntityBuilder
from tests.helpers.swing import one_tick_swings


@pytest.fixture(autouse=True)
def _short_swings():
    """These ask what a blow gives, not when it lands."""
    with one_tick_swings():
        yield


def create_mock_entity(id, faction=Faction.HERO_GUILD, role=EntityRole.HERO, pos=(0,0), hp=100, readiness=100.0, evolution_level=1):
    return (V2EntityBuilder(id)
            .kind("ACTOR")
            .location(*pos)
            .identity(faction=faction)
            .identity(role=role)
            .combat(hp=hp, max_hp=hp, atk=100, readiness=readiness)
            .identity(evolution_level=evolution_level)
            .build())

def test_combat_reward_consolidation_xp_gold():
    """
    RPG-1699: unified_reward_consolidation
    P0.4: Verify that combat rewards flow through ResourceTransferIntent and NOT CombatUpdate fields.
    """
    attacker = create_mock_entity(1, hp=100)
    # Monster with level 5
    monster = create_mock_entity(2, faction=Faction.MONSTER_HORDE, role=EntityRole.MONSTER, hp=10, evolution_level=5)
    
    state = AuthoritativeState(tick=1, seed=1, entities={1: attacker, 2: monster})
    
    # Hero attacks Monster
    update = StateUpdate(entity_updates={
        1: EntityUpdate(
            entity_id=1, 
            task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": 2})
        )
    })
    
    # 1. Refine the update
    refined = AuthoritativeApplyPipeline.refine(state, update)
    
    # 2. Check Attacker's update
    attacker_upd = refined.entity_updates[1]
    
    # XP and Gold gain should NOT be in CombatUpdate (AttributeError if we try to access them)
    with pytest.raises(AttributeError):
        _ = attacker_upd.combat.xp_gain
    with pytest.raises(AttributeError):
        _ = attacker_upd.combat.gold_gain
        
    # Rewards should have been processed into component updates
    assert attacker_upd.identity.evolution_level_set == 1  # 24 XP does not reach level 2 (fight-XP shape values, owner #1045 7410894649)
    assert attacker_upd.identity.evolution_points_delta == 24  # kill_xp: 8 x min(5/1, 3.0) x 1 (no band) = 24, held at level 1; step 2: owner #1045 7373111350 A
    assert attacker_upd.inventory is None or attacker_upd.inventory.gold_delta == 0  # a kill mints no coin (EXCH-02, decision 38)
    
    # Check that they came from a successful COMBAT intent
    assert any(res.source_kind == "COMBAT" and res.accepted for res in attacker_upd.intent_results)
    
    # 3. Apply the generation
    final_state = ApplyPath.apply_generation(state, refined)
    
    # 4. Verify results
    final_attacker = final_state.entities[1]
    assert final_attacker.inventory.gold == 0  # a kill mints no coin (EXCH-02, decision 38)
    assert final_attacker.identity.evolution_level == 1  # owner #1045 7410894649
    assert final_attacker.identity.evolution_points == 24
    assert final_state.entities[2].combat.alive is False

def test_skill_reward_consolidation():
    """
    Verify that skill usage also consolidates rewards into intents.
    """
    attacker = create_mock_entity(1, hp=100)
    attacker = replace(attacker, identity=replace(attacker.identity, learned_skills={"power_strike"}))
    monster = create_mock_entity(2, faction=Faction.MONSTER_HORDE, role=EntityRole.MONSTER, hp=10, evolution_level=2)
    
    state = AuthoritativeState(tick=1, seed=1, entities={1: attacker, 2: monster})
    
    update = StateUpdate(entity_updates={
        1: EntityUpdate(
            entity_id=1, 
            task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "SKILL", "skill_id": "power_strike", "target_id": 2})
        )
    })
    
    refined = AuthoritativeApplyPipeline.refine(state, update)
    attacker_upd = refined.entity_updates[1]
    
    # Check processed rewards
    assert attacker_upd.identity.evolution_level_set == 1  # 8 x 2/1 = 16, below level 2 (fight-XP shape values, owner #1045 7410894649)
    assert attacker_upd.identity.evolution_points_delta == 16
    assert any(res.source_kind == "COMBAT" and res.accepted for res in attacker_upd.intent_results)
    
    final_state = ApplyPath.apply_generation(state, refined)
    assert final_state.entities[1].identity.evolution_level == 1  # owner #1045 7410894649
    assert final_state.entities[1].identity.evolution_points == 16

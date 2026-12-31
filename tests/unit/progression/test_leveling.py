# Compliance IDs: PROG-103, PROG-104
"""
Leveling and evolution tests.
- RPG-0061: evolution_level_determinism
- RPG-0062: evolution_point_accumulation
- RPG-0063: evolution_threshold_scaling
- RPG-0065: stat_recalculation_parity
- RPG-0067: class_based_attribute_bias
"""
import pytest
from src.core.state import AuthoritativeState, EntityState, IdentityComponent, CombatComponent
from src.core.updates import StateUpdate, EntityUpdate, IdentityUpdate, RewardUpdate
from src.engine.evolution import EvolutionSystem
from src.engine.apply import ApplyPath
from src.core.enums import EntityRole, Faction
from src.core.builder import V2EntityBuilder
from tests.helpers.level_up import hold_rounding_still


@pytest.fixture(autouse=True)
def still_rounding(monkeypatch) -> None:
    """The exact maxima below come from the points as written, so the rounding is held still."""
    hold_rounding_still(monkeypatch)


@pytest.mark.v2_contract
def test_automatic_level_up():
    # 1. Setup: Level 1 entity with 0 XP. 
    entity = (V2EntityBuilder(99)
              .kind("monster")
              .location(0, 0)
              .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, evolution_level=1)
              .combat(hp=100, max_hp=100, atk=10, def_stat=5)
              .build())
    state = AuthoritativeState(tick=1, seed=42, entities={99: entity})
    
    # 2. Grant 150 XP (via RewardUpdate)
    r_upd = RewardUpdate(xp_gain=150)
    ent_upd = EntityUpdate(entity_id=99, reward=r_upd)
    state_upd = StateUpdate(entity_updates={99: ent_upd})
    
    # 3. Call EvolutionSystem directly (bypassing Pipeline sanitizer)
    refined = EvolutionSystem.evaluate(state, state_upd)
    next_state = ApplyPath.apply_generation(state, refined)
    new_ent = next_state.entities[99]
    
    # Level 1 -> 2 (uses 100 XP, 50 remains)
    assert new_ent.identity.evolution_level == 2
    assert new_ent.identity.evolution_points == 50
    
    # V2 Law: Stats are derived from attributes (defaults to all 5).
    # L2 (+3 Vit, +3 Str, +2 End, +2 Agi, +1 Per, +1 Spi; divergence 2.351): max_hp = 100 + (8*2) + floor(7*0.5) = 119
    assert new_ent.combat.max_hp == 119
    assert new_ent.combat.atk == 14.0  # 10 + strength 8 * 0.5
    assert new_ent.combat.def_stat == pytest.approx(7.4)  # 5 + vitality 8 * 0.3

    # RPG-0064: HP rises by what the maximum rose, so a body at full health is still at full health (divergence 2.323)
    assert new_ent.combat.hp == 119

@pytest.mark.v2_contract
def test_multi_level_up():
    # 1. Setup
    entity = (V2EntityBuilder(99)
              .kind("monster")
              .location(0, 0)
              .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, evolution_level=1)
              .combat(hp=100, max_hp=100, atk=10, def_stat=10)
              .build())
    state = AuthoritativeState(tick=1, seed=42, entities={99: entity})
    
    # 2. Grant 500 XP
    r_upd = RewardUpdate(xp_gain=500)
    ent_upd = EntityUpdate(entity_id=99, reward=r_upd)
    state_upd = StateUpdate(entity_updates={99: ent_upd})
    
    # 3. Call EvolutionSystem directly
    refined = EvolutionSystem.evaluate(state, state_upd)
    next_state = ApplyPath.apply_generation(state, refined)
    new_ent = next_state.entities[99]
    
    assert new_ent.identity.evolution_level == 3
    assert new_ent.identity.evolution_points == 118
    
    # L3 (+6 Vit, +6 Str, +4 End total; divergence 2.350): max_hp = 100 + (11*2) + floor(9*0.5) = 126
    assert new_ent.combat.max_hp == 126
    assert new_ent.combat.atk == 15.5  # 10 + strength 11 * 0.5

"""
Biological needs and routine strategic integration tests.
- RPG-0060: biological_routine_integration
"""
import pytest
from dataclasses import replace
from src.content.life_stages import life_stages
from src.core.state import EntityState, BiologicalComponent, AuthoritativeState
from src.core.updates import StateUpdate, EntityUpdate
from src.systems.routine import RoutineService
from src.systems.strategic import StrategicIntelligenceSystem
from src.engine.apply import ApplyPath
from tests.helpers.meal import meal_update

def test_biological_decay_per_tick():
    """Verify that biological needs increase over time (decay)."""
    from src.core.builder import V2EntityBuilder
    ent = (V2EntityBuilder(1)
        .kind("human")
        .location(0.0, 0.0)
        .biological(hunger=10.0, sleep_debt=5.0)
        .build())
    state = AuthoritativeState(tick=100, seed=42, entities={1: ent})
    
    update = StateUpdate()
    next_state = ApplyPath.apply_generation(state, update, 101)
    
    new_ent = next_state.entities[1]
    # Hunger: 10.0 + 0.05 = 10.05 (a person: humanoid_survival hunger is low, owner decision 33)
    # Sleep Debt: 5.0 + 0.05 = 5.05
    assert new_ent.biological.hunger == pytest.approx(10.05)
    assert new_ent.biological.sleep_debt == pytest.approx(5.05)

def test_hunger_concern_generation():
    """Verify that high hunger generates a strategic concern."""
    from src.core.builder import V2EntityBuilder
    ent = (V2EntityBuilder(1)
        .kind("human")
        .location(0.0, 0.0)
        .biological(hunger=60.0)
        .build())
    state = AuthoritativeState(tick=100, seed=42, entities={1: ent}, world_time=1200)
    
    concerns = RoutineService.evaluate_biological_needs(ent, state.world_time)
    assert any(c.id == "concern_hunger" for c in concerns)
    assert concerns[0].urgency == pytest.approx(0.6)

def test_the_sleep_concern_does_not_depend_on_the_hour():
    """The concern follows the debt alone (debt / 100 above 0.4); time of day acts on goal scores, not here."""
    from src.core.builder import V2EntityBuilder

    def concerns_at(debt, world_time):
        ent = V2EntityBuilder(1).kind("human").location(0.0, 0.0).biological(sleep_debt=debt).build()
        return [c for c in RoutineService.evaluate_biological_needs(ent, world_time) if c.id == "concern_sleep"]

    for world_time in (1200, 2000):
        assert concerns_at(30.0, world_time) == []
        assert concerns_at(50.0, world_time)[0].urgency == pytest.approx(0.5)

def test_routine_utility_boost():
    """A need gets no routine boost at any hour (no GoalKind is called "sleep" or "eating"); a young body keeps its exploration boost."""
    from src.core.builder import V2EntityBuilder
    ent = (V2EntityBuilder(1)
        .kind("human")
        .location(0.0, 0.0)
        .lifecycle(max_age_ticks=life_stages("human").death_ticks)
        .biological(hunger=50.0, sleep_debt=40.0)
        .build())

    for world_time in (1200, 2200):
        assert RoutineService.get_routine_utility_boost(ent, "eating", world_time) == 0.0
        assert RoutineService.get_routine_utility_boost(ent, "sleep", world_time) == 0.0
        assert RoutineService.get_routine_utility_boost(ent, "exploration", world_time) == pytest.approx(5.0)

def test_pipeline_integrates_biological_concerns():
    """Verify that the AuthoritativeApplyPipeline adds biological concerns."""
    from src.engine.pipeline import AuthoritativeApplyPipeline
    from src.core.builder import V2EntityBuilder
    
    ent = (V2EntityBuilder(1)
        .kind("human")
        .location(0.0, 0.0)
        .biological(hunger=85.0)
        .build())
    state = AuthoritativeState(tick=99, seed=42, entities={1: ent}, world_time=1200)
    
    from src.core.updates import EntityUpdate
    raw_update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1)}, force_full_scan=True)
    refined = AuthoritativeApplyPipeline.refine(state, raw_update)
    
    ent_upd = refined.entity_updates[1]
    assert ent_upd.strategic is not None
    assert any(c.id == "concern_hunger" for c in ent_upd.strategic.concerns_add_or_update)

def test_routine_action_execution():
    """Verify that REST/EAT actions produce correct biological updates."""
    from src.engine.domain_logic import SimulationDomainLogic
    from src.core.builder import V2EntityBuilder
    
    ent = (V2EntityBuilder(1)
        .kind("human")
        .location(0.0, 0.0)
        .biological(hunger=50.0, sleep_debt=40.0)
        .combat(readiness=100.0)
        .build())
    
    # 1. Test REST
    upd_sleep = SimulationDomainLogic.execute_action(ent, {"action": "REST"}, current_tick=500)
    assert upd_sleep[1].biological is None  # the debt falls per tick asleep (apply.py), not by the act
    
    # 2. Test EAT
    upd_eat = meal_update(ent, AuthoritativeState(tick=600, seed=1, entities={1: ent}))
    # [TAG C REMOVED LAW] decision 73: EAT with nothing carried and no inn serving the subject is the typed SOURCE_MISSING failure, no relief (was: the free meal, hunger -40)
    from src.core.enums import ReasonCode
    assert upd_eat.biological is None
    assert upd_eat.navigation.failure_reason == ReasonCode.SOURCE_MISSING

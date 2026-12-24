import pytest
from src.core.state import RegionState, EntityState
from src.world.environment import EnvironmentService, hazard_full_health_ticks
from src.core.builder import V2EntityBuilder

def test_weather_modifiers():
    region = RegionState(
        id="reg_1", name="R1", bounds=(0,0,10,10),
        weather="STORM"
    )
    # Corrected method name: get_weather_multipliers
    mods = EnvironmentService.get_weather_multipliers(region)
    
    assert mods["perception"] == 0.7
    assert mods["evasion"] == 0.8

def test_hazard_drain_scaling():
    region = RegionState(
        id="reg_1", name="R1", bounds=(0,0,10,10),
        hazard_level=0.5,
        calamity_intensity=1.0 # 2x multiplier
    )
    entity = V2EntityBuilder(1).identity(role=0).combat(hp=1200, max_hp=1200).build()
    
    drain = sum(EnvironmentService.calculate_hazard_drain(region, entity, tick) for tick in range(hazard_full_health_ticks()))
    assert drain == 1200  # 0.5 * (1 + 1) = 1.0: the whole max_hp

def test_miasma_effect():
    region = RegionState(
        id="reg_1", name="R1", bounds=(0,0,10,10),
        hazard_level=0.2,
        active_modifiers=["MIASMA"]
    )
    entity = V2EntityBuilder(1).identity(role=0).combat(hp=1200, max_hp=1200).build()
    
    drain = sum(EnvironmentService.calculate_hazard_drain(region, entity, tick) for tick in range(hazard_full_health_ticks()))
    assert drain == pytest.approx(360, abs=1)  # 0.2 * 1.5 = 0.3 of the whole max_hp

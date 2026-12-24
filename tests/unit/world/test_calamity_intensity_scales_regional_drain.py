"""A calamity's intensity raises the regional hazard drain an entity takes: the loss over a window follows hazard_level * (1 + calamity_intensity).

Source: src/world/environment.py (EnvironmentService.calculate_hazard_drain). Note: the producer that raises calamity_intensity in a live run is the
disclosed unwired part (TCK-20260914-CALAMITY-INTENSITY-PRODUCER-NEVER-FIRES); this test pins the consumer.
"""
import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import RegionState
from src.world.environment import EnvironmentService, hazard_full_health_ticks

MAX_HP = 100


def _loss_over_the_window(calamity_intensity: float) -> int:
    region = RegionState(id="r", name="R", bounds=(0, 0, 10, 10), hazard_level=0.5, hazard_kind="PHYSICAL", calamity_intensity=calamity_intensity)
    hero = V2EntityBuilder(1).kind("hero").location(1.0, 1.0).combat(hp=MAX_HP, max_hp=MAX_HP).build()
    return sum(EnvironmentService.calculate_hazard_drain(region, hero, tick) for tick in range(hazard_full_health_ticks()))


@pytest.mark.parametrize("intensity", [0.0, 0.4, 1.0])
def test_the_total_over_a_window_follows_hazard_times_one_plus_calamity_intensity(intensity):
    assert _loss_over_the_window(intensity) == pytest.approx(0.5 * (1.0 + intensity) * MAX_HP, abs=1)


def test_a_higher_calamity_intensity_never_lowers_the_total():
    totals = [_loss_over_the_window(i / 10) for i in range(0, 11)]
    assert totals == sorted(totals) and totals[-1] > totals[0]

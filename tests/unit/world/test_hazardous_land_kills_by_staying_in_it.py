"""Hazardous land takes a share of a body's max_hp per tick (Bible ch05 "Hazard Impacts"): the time to death follows the level, not the body's size.

The time from full health is 1 / (level / D - 1 / H) ticks: D is the data value (hazard_settings.yaml), H the natural-healing period (awake or resting).
"""
from dataclasses import replace
from math import ceil

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.core.updates import StateUpdate
from src.engine.apply import ApplyPath
from src.engine.natural_healing import HEALING
from src.engine.sleep_debt import is_asleep
from src.engine.world_dynamics import WorldDynamicsSystem
from src.systems.world_systems.generator import EntityGenerator
from src.world.environment import EnvironmentService, hazard_full_health_ticks

LEVELS = (1.0, 2.0, 3.0, 4.0)


def _state(level: float, max_hp: int, kind: str = "undead", resting: bool = False) -> AuthoritativeState:
    """``kind`` is by default one with no protection against natural land, so it takes the whole drain the level sets."""
    body = (V2EntityBuilder(7).kind(kind).location(5.0, 5.0)
            .combat(hp=max_hp, max_hp=max_hp).lifecycle(active=True, age_ticks=0, max_age_ticks=10**9).build())
    if resting:
        body = replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))
        assert is_asleep(body)
    region = RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=level, hazard_kind="NATURAL_TERRAIN")
    return AuthoritativeState(tick=0, seed=42, entities={7: body}, regions={"deep": region})


def _ticks_to_death(state: AuthoritativeState, limit: int) -> int:
    """World dynamics and the apply step in turn, with the body's needs held at nothing, so only the land and natural healing act."""
    needs, task, generator = state.entities[7].biological, state.entities[7].task, EntityGenerator(42)
    for tick in range(limit):
        state = ApplyPath.apply_generation(state, WorldDynamicsSystem.resolve_dynamics(state, StateUpdate(), generator), next_tick=tick + 1)
        body = state.entities[7]
        if not body.combat.alive:
            return tick + 1
        state = replace(state, entities={7: replace(body, biological=needs, task=task)})
    raise AssertionError(f"alive after {limit} ticks with {state.entities[7].combat.hp} HP")


@pytest.mark.parametrize("resting", [False, True], ids=["awake", "resting"])
@pytest.mark.parametrize("max_hp", [60, 900])  # below about 40 HP one whole point is itself 3 to 5% of the body, so the rounding alone can pass the 5%
@pytest.mark.parametrize("level", LEVELS)
def test_the_time_to_death_is_the_designed_one_for_a_small_and_a_large_body(level: float, max_hp: int, resting: bool) -> None:
    healing = HEALING.resting_ticks if resting else HEALING.awake_ticks
    designed = 1.0 / (level / hazard_full_health_ticks() - 1.0 / healing)
    assert _ticks_to_death(_state(level, max_hp, resting=resting), limit=int(designed * 1.2)) == pytest.approx(designed, rel=0.05)


@pytest.mark.parametrize("level", LEVELS)
def test_a_species_at_home_on_the_land_loses_nothing(level: float) -> None:
    state = _state(level, 100, kind="wolf")
    region, wolf = state.regions["deep"], state.entities[7]
    assert all(EnvironmentService.calculate_hazard_drain(region, wolf, tick) == 0 for tick in range(hazard_full_health_ticks()))


@pytest.mark.parametrize("rate_level, max_hp", [(1.0, 30), (2.7, 113), (4.0, 900)])
def test_the_whole_points_add_up_to_the_exact_loss_over_any_window(rate_level: float, max_hp: int) -> None:
    state = _state(rate_level, max_hp)
    region, body = state.regions["deep"], state.entities[7]
    for start, ticks in ((0, 1), (3, 50), (977, 1200)):
        lost = sum(EnvironmentService.calculate_hazard_drain(region, body, tick) for tick in range(start, start + ticks))
        assert abs(lost - ticks * rate_level * max_hp / hazard_full_health_ticks()) < 1.0


@pytest.mark.parametrize("max_hp", [60, 120, 900])
@pytest.mark.parametrize("start", [0, 1200, 11987])
def test_no_tick_takes_more_than_the_rate_rounded_up_while_the_level_grows(max_hp: int, start: int) -> None:
    """The total is exact only at a constant level (divergence 2.291 Limits); a level that grows every tick still never costs a burst."""
    state = _state(3.0, max_hp)
    region, body, losses = state.regions["deep"], state.entities[7], []
    for step in range(400):
        level = 3.0 + 0.01 * step  # the growth of a region whose trauma is above 50
        lost = EnvironmentService.calculate_hazard_drain(replace(region, hazard_level=level), body, start + step)
        assert 0 <= lost <= ceil(level * max_hp / hazard_full_health_ticks())
        losses.append(lost)
    assert sum(losses) > 0

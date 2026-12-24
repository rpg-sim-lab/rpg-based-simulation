"""SYNTHETIC worked example of the staging steps (tests/helpers/staging.py).

Label: **synthetic**. It claims nothing about any gameplay rule: it shows how a scene is staged, run and read,
and asserts only what the helpers report.

Declared lane: `perf-cert-arena` (its pytest step lists `tests/mechanic_scenarios`).
"""
import pytest

from tests.helpers.clock import NIGHT_WORLD_TIME
from tests.helpers.scenario import compile_world, delta, occurs_within, run_with_control
from tests.helpers.staging import at_time, pick_body, place_food, stage, with_needs

LANE = "perf-cert-arena"
LABEL = "synthetic"
WORLD = "mechanic_scenario_combat_judgement_withdrawal"

pytestmark = [pytest.mark.domain("substrate"), pytest.mark.level("mechanic_scenario")]


def test_example_body_needs_time_and_food_then_occurrence_and_effect():
    """Toy claim: both arms trace their ticks, and the staged hunger and food are on the treatment arm only."""
    orc = pick_body(compile_world(WORLD), species="orc")
    here = compile_world(WORLD).entities[orc].navigation.position
    scene = stage(with_needs(orc, hunger=90.0), at_time(NIGHT_WORLD_TIME),
                  place_food("berry_thicket", here, 2, world_id="frontier_living_world"))

    result = run_with_control(lambda: compile_world(WORLD), ticks=3, stage_treatment=scene,
                              stage_control=at_time(NIGHT_WORLD_TIME),
                              check_setup=lambda s, arm: (s.entities[orc].biological.hunger == 90.0) == (arm == "treatment"),
                              observe=lambda s: len(s.resource_nodes),
                              trace=lambda s: (s.tick, s.entities[orc].biological.hunger))

    assert occurs_within(result.treatment, lambda entry: entry[0] == 2, ticks=3)
    assert delta(result.treatment, lambda s: s.tick) == 3
    assert result.treatment.observed == result.control.observed + 1
    assert result.treatment.initial_state.entities[orc].biological.hunger == 90.0
    assert result.control.initial_state.entities[orc].biological.hunger != 90.0

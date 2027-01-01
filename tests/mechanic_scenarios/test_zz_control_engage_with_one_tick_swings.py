"""Temporary control run, reverted in the next commit: the engage scene with a swing of one tick."""
from tests.helpers.swing import one_tick_swings
from tests.mechanic_scenarios import (
    test_combat_engage_objective_kind_through_kernel as scene,
)


def test_control_engage_scene_with_one_tick_swings() -> None:
    with one_tick_swings():
        scene.test_control_a_timid_body_that_breaks_off_leaves_the_foe_alone()

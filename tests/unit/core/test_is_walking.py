"""A slow body in the middle of a step counts as walking (TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS)."""
from __future__ import annotations

import pytest

from src.core.navigation_component import NavigationComponent, is_walking

pytestmark = pytest.mark.domain("substrate")

WINDOW = 3


@pytest.mark.parametrize("tick, walking", [(11, True), (14, True), (16, True), (17, False)])
def test_a_body_in_the_middle_of_a_seven_tick_step_is_walking_until_the_step_ends(tick, walking):
    assert is_walking(NavigationComponent(last_moved_tick=10, step_ready_tick=17.0), tick, WINDOW) is walking


def test_a_body_that_stopped_long_ago_is_still():
    assert not is_walking(NavigationComponent(last_moved_tick=10, step_ready_tick=11.0), 100, WINDOW)


def test_the_clock_left_over_from_an_old_step_does_not_count():
    assert not is_walking(NavigationComponent(last_moved_tick=10, step_ready_tick=17.25), 100, WINDOW)


def test_a_quick_step_counts_for_the_whole_window():
    assert is_walking(NavigationComponent(last_moved_tick=10, step_ready_tick=11.0), 13, WINDOW)
    assert not is_walking(NavigationComponent(last_moved_tick=10, step_ready_tick=11.0), 14, WINDOW)


def test_a_body_that_never_stepped_is_still():
    assert not is_walking(NavigationComponent(), 0, WINDOW)

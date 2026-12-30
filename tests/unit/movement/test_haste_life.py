"""Haste, how much a walk is worth, lives only with the walk it was written for (TCK-20261228-RUNNING-COSTS-BREATH)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import haste_in_force
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine.apply import ApplyPath

pytestmark = pytest.mark.domain("movement")

HELD = (20.0, 0.0)
OTHER = (30.0, 0.0)


def _body():
    body = V2EntityBuilder(1).kind("human").location(0.0, 0.0).navigation(movement_mode=MovementMode.PURSUE, target=HELD).lifecycle(active=True).build()
    return replace(body, navigation=replace(body.navigation, haste=40.0))


def _after(navigation: NavigationUpdate) -> float:
    """The stored haste after ``navigation``, which the pending reading must agree with."""
    body = _body()
    update = EntityUpdate(entity_id=1, navigation=navigation)
    stored = ApplyPath.apply_generation(AuthoritativeState(entities={1: body}, tick=1, seed=1), StateUpdate(entity_updates={1: update})).entities[1]
    assert haste_in_force(body, update) == stored.navigation.haste
    return stored.navigation.haste


@pytest.mark.parametrize("navigation", [
    NavigationUpdate(target_set=OTHER),
    NavigationUpdate(movement_mode_set=MovementMode.RETREAT),
    NavigationUpdate(target_set=HELD, movement_mode_set=MovementMode.WANDER),
    NavigationUpdate(target_clear=True),
], ids=["new_target", "mode", "held_target_with_a_mode", "cleared"])
def test_a_new_walk_without_haste_means_none(navigation):
    assert _after(navigation) == 0.0


@pytest.mark.parametrize("navigation", [
    NavigationUpdate(target_set=HELD),
    NavigationUpdate(moved_recently_set=True, step_ready_tick_set=3.0, step_stamina_paid=1.0),
    NavigationUpdate(failure_reason="OCCUPANCY_VIOLATION", wait_count_delta=1),
], ids=["re_affirmed", "step", "failure"])
def test_the_held_walk_keeps_its_haste(navigation):
    assert _after(navigation) == 40.0


def test_a_decision_writes_the_haste_of_its_walk():
    assert _after(NavigationUpdate(target_set=OTHER, movement_mode_set=MovementMode.RETREAT, haste_set=55.0)) == 55.0


def test_a_merged_earlier_haste_does_not_reach_a_later_new_walk():
    hasty = NavigationUpdate(target_set=OTHER, movement_mode_set=MovementMode.RETREAT, haste_set=55.0)
    later = NavigationUpdate(target_set=(1.0, 1.0))
    assert _after(hasty.merge(later)) == 0.0
    assert _after(later.merge(hasty)) == 55.0

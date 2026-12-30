"""When to run is weighed at each tile: what the walk is worth against the breath it costs (TCK-20261228-RUNNING-COSTS-BREATH)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.movement_modes import Gait, MovementMode
from src.core.state import AuthoritativeState, StatusEffectState
from src.core.updates import EntityUpdate, NavigationUpdate
from src.engine import walking_clock
from src.engine.movement import MovementSystem
from src.engine.tactical_approach import remember_chase, with_haste

pytestmark = pytest.mark.domain("movement")


def _body(kind: str = "human", *, stamina: float = 100.0, effects: tuple = (), haste: float = 0.0, at: float = 0.0):
    body = V2EntityBuilder(1).kind(kind).location(at, 0.0).navigation(movement_mode=MovementMode.PURSUE, target=(20.0, 0.0)).lifecycle(active=True).build()
    return replace(body, stamina=replace(body.stamina, current=stamina), combat=replace(body.combat, status_effects=list(effects)),
                   navigation=replace(body.navigation, haste=haste))


@pytest.mark.parametrize("danger, share_left", [(60.0, 0.2), (40.0, 0.5)], ids=["about_a_fifth", "about_half"])
def test_a_person_on_plain_ground_runs_until_that_share_of_its_breath_is_left(danger, share_left):
    stamina = 100.0
    while walking_clock.step_gait(_body(stamina=stamina), 1.0, danger) is Gait.RUN:
        stamina -= 6.0
    assert stamina / 100.0 == pytest.approx(share_left, abs=0.05)


@pytest.mark.parametrize("kind, tile_cost", [("wolf", 1.0), ("dragonkin", 1.0), ("human", 0.5)], ids=["wolf", "a_tile_a_tick", "road"])
def test_a_body_that_gains_nothing_never_runs(kind, tile_cost):
    assert walking_clock.running_gain(_body(kind), tile_cost) == 0.0
    assert walking_clock.step_gait(_body(kind), tile_cost, 1000.0) is Gait.WALK


@pytest.mark.parametrize("body", [
    _body(stamina=5.0),
    _body(stamina=29.0, effects=(StatusEffectState(kind="out_of_breath", source="stamina_points"),)),
], ids=["not_a_running_tile_left", "out_of_breath"])
def test_a_body_without_the_breath_walks(body):
    assert not walking_clock.may_run(body)
    assert walking_clock.step_gait(body, 1.0, 1000.0) is Gait.WALK


@pytest.mark.parametrize("haste, price", [(0.0, 1.0), (60.0, 6.0)], ids=["walk", "run"])
def test_the_step_takes_the_gaits_time_and_price(haste, price):
    body = _body(haste=haste)
    state = AuthoritativeState(tick=1, seed=1, entities={1: body}, terrain={(x, 0): "plain" for x in range(0, 30)})
    update = MovementSystem.resolve_move(state, body, (20.0, 0.0), MovementMode.PURSUE)[1]
    assert update.stamina_update.current_delta == -price
    assert update.navigation.step_stamina_paid == price
    assert update.navigation.step_ready_tick_set == pytest.approx(1.0 + (1.0 if haste else 1.25))


def _chase(quarry_x: float, previous_x: float, moved: int) -> float | None:
    quarry = _body(at=quarry_x)
    quarry = replace(quarry, id=2, navigation=replace(quarry.navigation, last_position=(previous_x, 0.0), last_moved_tick=moved))
    update = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=(quarry_x, 0.0), movement_mode_set=MovementMode.INTERCEPT))
    chase = remember_chase(_body(), quarry, 100, 50.0, update).navigation
    assert chase is not None
    return chase.haste_set


@pytest.mark.parametrize("quarry_x, previous_x, moved, haste", [(3.0, 2.0, 100, 50.0), (3.0, 4.0, 100, None), (3.0, 2.0, 1, None)],
                         ids=["drawing_away", "closing_in", "long_still"])
def test_a_chase_is_worth_the_strikes_bid_only_while_the_quarry_draws_away_or_passes(quarry_x, previous_x, moved, haste):
    assert _chase(quarry_x, previous_x, moved) == haste


def test_no_worth_states_nothing():
    update = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=(1.0, 0.0)))
    assert with_haste(update, 0.0) is update
    assert with_haste(update, 12.0).navigation.haste_set == 12.0

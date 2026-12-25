"""A kill earlier in the tick and the closing rules (Bible ch02, A Kill Is Final Within The Tick; COMB-012): a killed body takes no closing step, and a
killed quarry is no quarry, so the body that was after it neither holds nor waits for it."""
from __future__ import annotations

import pytest

from src.core.state import AuthoritativeState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.pipeline_phases.movement import MovementPhase
from tests.unit.engine.test_closing_bodies_meet import MAX_HP, _pair, _three

ALLY, NEAR, FAR = 1, 2, 3


def _steps(bodies, killed=None) -> dict[int, tuple[float, float] | None]:
    """Where each body steps in the movement pass, with one of them killed by the actions pass before it."""
    hit = {killed: EntityUpdate(killed, combat=CombatUpdate(damage_taken=MAX_HP, hp_delta=-MAX_HP, alive_set=False, outcome_kind="KILL"))} if killed else {}
    state = AuthoritativeState(tick=1, seed=42, entities={b.id: b for b in bodies})
    moved = MovementPhase.route_movement_intent(state, StateUpdate(entity_updates=hit)).entity_updates
    return {b.id: moved[b.id].new_position if b.id in moved else None for b in bodies}


@pytest.mark.parametrize("killed", [1, 2])
def test_a_killed_closing_body_takes_no_step(killed: int) -> None:
    steps = _steps(_pair((10.0, 10.0), (14.0, 10.0)), killed)
    assert steps[killed] is None
    assert steps[3 - killed] is not None, "the living one goes on with the move it holds"


def test_control_both_closing_bodies_step_when_neither_was_killed() -> None:
    assert None not in _steps(_pair((10.0, 10.0), (14.0, 10.0))).values()


def test_the_claim_beside_a_living_quarry_is_waited_out_and_beside_a_killed_one_is_walked_around() -> None:
    alive, dead = _steps(_three()), _steps(_three(), killed=FAR)
    assert alive[ALLY] == dead[ALLY] == (11.0, 10.0), "the ally claims the middle tile in both"
    assert alive[NEAR] is None, "it waits, because the claimed tile touches the living quarry"
    assert dead[FAR] is None and dead[NEAR] not in (None, (11.0, 10.0)), "no quarry: the ordinary sidestep"

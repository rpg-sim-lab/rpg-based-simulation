"""Every estimate of a walk counts it at the body's own pace, once (TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS).

A wolf takes 1 tick a plain tile and a troll 1.75; both stand the same distance from the same place."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals import scorers
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState
from src.engine import tactical_rest, work_shift
from src.engine.need_pull import step_travel_ticks
from src.engine.starvation import STARVING_LINE

pytestmark = pytest.mark.domain("substrate")


def _body(kind: str, **bio: float):
    body = V2EntityBuilder(1).kind(kind).location(0.0, 0.0).combat(hp=4, max_hp=100, alive=True).build()
    return replace(body, biological=replace(body.biological, **bio))


@pytest.mark.parametrize("kind, ticks", [("wolf", 40.0), ("troll", 70.0)])
def test_a_goal_scorer_counts_the_walk_at_the_bodys_pace(kind, ticks):
    assert scorers._travel_ticks(_body(kind), (40.0, 0.0)) == ticks


def test_a_whole_step_multiplies_the_walk_and_not_the_shift():
    assert step_travel_ticks((0.0, 0.0), (10.0, 0.0), 1.75, 200.0, (14.0, 0.0)) == 14.0 * 1.75 + 200.0
    assert step_travel_ticks((0.0, 0.0), (10.0, 0.0), 1.0, 200.0, (14.0, 0.0)) == 214.0


@pytest.mark.parametrize("kind, survives", [("wolf", True), ("troll", False)])
def test_a_shift_is_survivable_by_the_ticks_the_body_needs_for_the_walks(monkeypatch, kind, survives):
    """Past the starvation line with 4 hp and one hp lost every 60 ticks, 30 tiles of walking and the shift: the wolf's 230 ticks leave it alive, the troll's 252.5 do not."""
    body = _body(kind, hunger=STARVING_LINE)
    monkeypatch.setattr(work_shift, "need_rates", lambda entity: (0.05, 0.05))
    monkeypatch.setattr(work_shift, "meal_position_after", lambda state, work_pos, subject: (30.0, 0.0))
    assert work_shift.shift_survivable(body, AuthoritativeState(tick=1, seed=1), (10.0, 0.0)) is survives


@pytest.mark.parametrize("kind, rests", [("wolf", False), ("troll", True)])
def test_a_slow_body_finds_the_same_bed_too_far_and_rests_where_it_stands(monkeypatch, kind, rests):
    """Sleep debt 92 at 0.05 a tick, the bed 100 tiles off: a wolf arrives at 97, short of the 98 line, and walks on; a troll would arrive at 100.75 and lies down."""
    body = _body(kind, sleep_debt=92.0)
    monkeypatch.setattr(tactical_rest, "need_rates", lambda entity: (0.05, 0.05))
    monkeypatch.setattr(tactical_rest, "_fatigue_target", lambda state, entity: (True, (100.0, 0.0)))
    state = AuthoritativeState(tick=1, seed=1, entities={1: body}, buildings={5: BuildingState(id=5, kind="inn", position=(100.0, 0.0), functional=True)})
    assert (tactical_rest.rest_in_place_update(state, body, []) is not None) is rests

"""TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS: a body holding "injured" needs more ticks for the same way, and walks at its old pace once healed.

One body alone on open flat ground walks toward a far point, with the real kernel and default flags. It starts just under the share at which the state ends (80%), already holding it,
and its own natural healing takes it over that share during the run. Its ``max_hp`` of 9600 heals 1 HP a tick, so the tick it ends on is set by the health it starts with.
The control has the same body and the same state, with the state's movement effect switched off (pace 1.0). A wolf and a person."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Iterator, Tuple
from unittest import mock

import pytest

from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, StatusEffectState
from src.engine import body_states as engine_body_states
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, ScenarioRun, run_with_control

pytestmark = [pytest.mark.domain("movement"), pytest.mark.level("mechanic_scenario")]

BODY = 1
START, FAR = (10.0, 0.0), (90.0, 0.0)
MAX_HP = 9600
LEAVES_AT_HP = 7680  # 80 %
HURT_HP = LEAVES_AT_HP - 20
STEPS_WHILE_HURT = 10
TICKS = 45

KINDS = {"a_person": ("human", "town_council", "village_worker"), "a_wolf": ("wolf", "wild_beast_pack", "hungry_wolf")}


def _world(kind: str, faction: str, archetype: str) -> AuthoritativeState:
    body = make_entity(BODY, kind=kind, pos=START, hp=HURT_HP, max_hp=MAX_HP, readiness=100,
                       properties={"faction_id": faction, "archetype_id": archetype})
    body = replace(body,
                   combat=replace(body.combat, status_effects=(StatusEffectState(kind="injured", source="health_share"),)),
                   navigation=replace(body.navigation, target=FAR, movement_mode=MovementMode.WANDER,
                                      target_purpose=purpose_of(body, None, MovementMode.WANDER), target_gated=True),  # a held move with no stored purpose ends on its first tick
                   task=replace(body.task, work_kind="ENTITY_MOVE", payload={"target_position": FAR}))
    return make_state(entities=(body,), tick=1, seed=42, world_time=DAY_WORLD_TIME)


def _read(state: AuthoritativeState) -> Tuple[int, Tuple[float, float], bool]:
    body = state.entities[BODY]
    return state.tick, body.navigation.position, any(effect.kind == "injured" for effect in body.combat.status_effects)


@contextmanager
def _no_movement_effect() -> Iterator[None]:
    real = engine_body_states.body_state_rows
    with mock.patch.object(engine_body_states, "body_state_rows", lambda: tuple(replace(row, pace=1.0) for row in real())):
        yield


def _step_ticks(run: ScenarioRun) -> list:
    """The ticks on which the body came onto a new tile."""
    before, ticks = START, []
    for tick, position, _held in run.trace:
        if position != before:
            ticks.append(tick)
        before = position
    return ticks


def _healed_at(run: ScenarioRun) -> int:
    held = [row[2] for row in run.trace]
    assert held[0] and not held[-1] and held == sorted(held, reverse=True), f"held once, left once: {held}"
    return run.trace[held.index(False)][0]


@pytest.mark.parametrize("kind", KINDS.values(), ids=KINDS)
def test_a_hurt_body_needs_more_ticks_for_the_same_way_and_its_old_pace_returns(kind):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[BODY]
        assert body.combat.hp == HURT_HP and body.combat.max_hp == MAX_HP and _read(state)[2]
        return True

    result = run_with_control(lambda: _world(*kind), ticks=TICKS, observe=_read, trace=_read,
                              stage_treatment=lambda state: state, control_rule_off=_no_movement_effect, check_setup=check_setup)

    hurt, free = _step_ticks(result.treatment), _step_ticks(result.control)
    healed = _healed_at(result.treatment)
    assert len(hurt) >= STEPS_WHILE_HURT and len(free) >= STEPS_WHILE_HURT, f"it must walk: {result.treatment.trace}"
    assert hurt[STEPS_WHILE_HURT - 1] < healed, "the way is walked while still hurt"
    assert hurt[STEPS_WHILE_HURT - 1] > free[STEPS_WHILE_HURT - 1], f"hurt {hurt}, control {free}"

    after = [tick for tick in hurt if tick > healed + 2]
    free_gaps = {b - a for a, b in zip(free, free[1:])}
    assert len(after) >= 5, f"too few steps after healing to read a pace: {hurt}, healed at {healed}"
    assert {b - a for a, b in zip(after, after[1:])} <= free_gaps, f"old pace again: hurt {hurt}, control {free}"

"""TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS through the real kernel: a hunted, badly hurt body flees over several legs and never stands idle between them.

The arena is the chase arena of the live-target scenario (a human and an undead of the compiled world, four tiles apart, the eastern one at 3 hp), run with each kind as the hunted body.
The controls switch the wake off."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.engine.candidate_selector import MovementCandidateSelector
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios import test_entity_target_navigation_tracks_live_position_through_kernel as arena

TICKS = 30
MIN_LEGS = 3
HUNTED = [pytest.param(arena.SECOND, id="the_undead_flees"), pytest.param(arena.FIRST, id="the_human_flees")]


def _state(hunted):
    hunter = arena.FIRST if hunted == arena.SECOND else arena.SECOND
    return arena._arena(left=hunter, distance=arena.CHASE_DISTANCE, right_hp=arena.FLEEING_HP)


def _walled_in(hunted):
    """The same hunt with every tile around the hunted body blocked: it has nowhere to step."""
    state = _state(hunted)
    x, y = (int(v) for v in state.entities[hunted].navigation.position)
    walls = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    return replace(state, blocked_tiles=list(state.blocked_tiles) + walls)


def _run(state, hunted):
    def look(now):
        body = now.entities.get(hunted)
        if body is None or not body.combat.alive:
            return None
        return (body.task.work_kind, body.task.payload.get("reason"), bool(body.task.payload), body.navigation.position, body.task.payload.get("target_position"))

    return run_scenario(state, ticks=TICKS, observe=look, trace=look).trace


def _flight(trace):
    """The rows from the first flight step to the last one."""
    fleeing = [i for i, row in enumerate(trace) if row is not None and row[1] in MovementCandidateSelector.FLIGHT_REASONS]
    assert fleeing, "the hunted body never fled"
    return trace[fleeing[0]:fleeing[-1] + 1]


def _idle(rows):
    return [row for row in rows if row is not None and row[0] == "ENTITY_ACT" and not row[2]]


def _legs(rows):
    return {row[4] for row in rows if row is not None and row[1] in MovementCandidateSelector.FLIGHT_REASONS}


def _without_the_wake(monkeypatch):
    monkeypatch.setattr(MovementCandidateSelector, "flight_leg_done", staticmethod(lambda entity, tick: False))


@pytest.mark.parametrize("hunted", HUNTED)
def test_a_hunted_body_flees_over_several_legs_with_no_idle_tick_between_them(hunted):
    rows = _flight(_run(_state(hunted), hunted))

    assert len(_legs(rows)) >= MIN_LEGS, f"only {len(_legs(rows))} legs"
    assert not _idle(rows)


@pytest.mark.parametrize("hunted", HUNTED)
def test_control_without_the_wake_the_hunted_body_stands_between_legs(hunted, monkeypatch):
    _without_the_wake(monkeypatch)

    assert _idle(_flight(_run(_state(hunted), hunted)))


@pytest.mark.parametrize("hunted", HUNTED)
def test_control_a_cornered_body_keeps_its_cadence(hunted, monkeypatch):
    with_the_rule = _run(_walled_in(hunted), hunted)
    _without_the_wake(monkeypatch)

    start = _state(hunted).entities[hunted].navigation.position
    assert {row[3] for row in with_the_rule if row is not None} == {start}, "the setup does not corner the body"
    assert _run(_walled_in(hunted), hunted) == with_the_rule

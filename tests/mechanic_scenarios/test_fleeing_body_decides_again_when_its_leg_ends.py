"""TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS through the real kernel: a hunted body flees over several legs and never stands idle between them.

Both scenes are two bodies of the compiled frontier_extended (seed 42), four tiles apart, in the arena of the live-target scenario:
a small plant eater at full health hunted by a hungry wolf, and a timid human at full health, with the undead's own numbers, hunted by a brave undead
that it believes its equal. The human carries a full load, which makes it as slow as the undead, and is never injured.
The controls switch the wake off.
Idle ticks count from the first flight step until the hunted body dies or the window ends.
A body with no way out is test_a_walled_in_body_fights_the_one_beside_it.py's: it strikes and does not flee."""
from __future__ import annotations

import pytest

from src.engine.candidate_selector import MovementCandidateSelector
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.staging import pick_body, stage, with_needs
from tests.mechanic_scenarios import (
    test_entity_target_navigation_tracks_live_position_through_kernel as arena,
)

TICKS = {"eater": 90, "human": 80}
WOLF_HUNGER = 70.0
MIN_LEGS = 3
HUNTED = [pytest.param("eater", id="the_plant_eater_flees"), pytest.param("human", id="the_human_flees")]


def _state(hunted, monkeypatch):
    """The setup state and the hunted body's id."""
    if hunted == "human":
        return arena._arena(left=arena.SECOND, distance=arena.CHASE_DISTANCE, timid_equal=True, right_loaded=True), arena.FIRST
    compiled = compile_world(arena.WORLD_ID, arena.SEED)
    wolf, eater = pick_body(compiled, species="wolf"), pick_body(compiled, species="small_plant_eater")
    monkeypatch.setattr(arena, "FIRST", wolf)
    monkeypatch.setattr(arena, "SECOND", eater)
    state = arena._arena(left=wolf, distance=arena.CHASE_DISTANCE)
    return stage(with_needs(wolf, hunger=WOLF_HUNGER, sleep_debt=0.0))(state), eater


def _run(hunted, monkeypatch):
    state, body_id = _state(hunted, monkeypatch)

    def look(now):
        body = now.entities.get(body_id)
        if body is None or not body.combat.alive:
            return None
        return (body.task.work_kind, body.task.payload.get("reason"), bool(body.task.payload), body.navigation.position, body.task.payload.get("target_position"),
                tuple(effect.kind for effect in body.combat.status_effects))

    return run_scenario(state, ticks=TICKS[hunted], observe=look, trace=look).trace


def _flight(trace):
    """The rows from the first flight step until the hunted body dies or the window ends."""
    fleeing = [i for i, row in enumerate(trace) if row is not None and row[1] in MovementCandidateSelector.FLIGHT_REASONS]
    assert fleeing, "the hunted body never fled"
    return trace[fleeing[0]:next((i for i in range(fleeing[0], len(trace)) if trace[i] is None), len(trace))]


def _idle(rows):
    return [row for row in rows if row[0] == "ENTITY_ACT" and not row[2]]


def _legs(rows):
    return {row[4] for row in rows if row[1] in MovementCandidateSelector.FLIGHT_REASONS}


def _assert_the_human_is_never_injured(hunted, trace):
    if hunted == "human":
        assert not [row for row in trace if row is not None and "injured" in row[5]], "the hunted human became injured"


def _without_the_wake(monkeypatch):
    monkeypatch.setattr(MovementCandidateSelector, "flight_leg_done", staticmethod(lambda entity, tick: False))


@pytest.mark.parametrize("hunted", HUNTED)
def test_a_hunted_body_flees_over_several_legs_with_no_idle_tick_between_them(hunted, monkeypatch):
    trace = _run(hunted, monkeypatch)
    rows = _flight(trace)

    _assert_the_human_is_never_injured(hunted, trace)
    assert len(_legs(rows)) >= MIN_LEGS, f"only {len(_legs(rows))} legs"
    assert not _idle(rows)


@pytest.mark.parametrize("hunted", HUNTED)
def test_control_without_the_wake_the_hunted_body_stands_between_legs(hunted, monkeypatch):
    _without_the_wake(monkeypatch)

    trace = _run(hunted, monkeypatch)

    _assert_the_human_is_never_injured(hunted, trace)
    assert _idle(_flight(trace))

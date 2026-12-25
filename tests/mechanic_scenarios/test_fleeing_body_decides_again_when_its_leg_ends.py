"""TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS through the real kernel: a hunted, badly hurt body flees over several legs and never stands idle between them.

The arena is the chase arena of the live-target scenario (a human and an undead of the compiled world, four tiles apart, the eastern one at 3 hp), run with each kind as the hunted body.
The controls switch the wake off.
A badly hurt body is slower, so the human's legs take longer: its window is long enough for it to be run down, and its idle ticks count until it dies or the window ends.
A body with no way out is test_a_walled_in_body_fights_the_one_beside_it.py's: it strikes and does not flee."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.engine.candidate_selector import MovementCandidateSelector
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios import test_entity_target_navigation_tracks_live_position_through_kernel as arena

# The undead keeps away first and flees only from about tick 26; the human flees at once, and badly hurt it takes longer over each leg.
TICKS = {arena.SECOND: 90, arena.FIRST: 80}
MIN_LEGS = 3
HUNTED = [pytest.param(arena.SECOND, id="the_undead_flees"), pytest.param(arena.FIRST, id="the_human_flees")]


def _state(hunted):
    hunter = arena.FIRST if hunted == arena.SECOND else arena.SECOND
    return arena._arena(left=hunter, distance=arena.CHASE_DISTANCE, right_hp=arena.FLEEING_HP)


def _run(state, hunted):
    def look(now):
        body = now.entities.get(hunted)
        if body is None or not body.combat.alive:
            return None
        return (body.task.work_kind, body.task.payload.get("reason"), bool(body.task.payload), body.navigation.position, body.task.payload.get("target_position"))

    return run_scenario(state, ticks=TICKS[hunted], observe=look, trace=look).trace


def _flight(trace, hunted):
    """The rows from the first flight step: the human's until it dies or the window ends, the undead's to its last flight step."""
    fleeing = [i for i, row in enumerate(trace) if row is not None and row[1] in MovementCandidateSelector.FLIGHT_REASONS]
    assert fleeing, "the hunted body never fled"
    if hunted == arena.FIRST:
        return trace[fleeing[0]:next((i for i in range(fleeing[0], len(trace)) if trace[i] is None), len(trace))]
    return trace[fleeing[0]:fleeing[-1] + 1]


def _idle(rows):
    return [row for row in rows if row is not None and row[0] == "ENTITY_ACT" and not row[2]]


def _legs(rows):
    return {row[4] for row in rows if row is not None and row[1] in MovementCandidateSelector.FLIGHT_REASONS}


def _without_the_wake(monkeypatch):
    monkeypatch.setattr(MovementCandidateSelector, "flight_leg_done", staticmethod(lambda entity, tick: False))


@pytest.mark.parametrize("hunted", HUNTED)
def test_a_hunted_body_flees_over_several_legs_with_no_idle_tick_between_them(hunted):
    rows = _flight(_run(_state(hunted), hunted), hunted)

    assert len(_legs(rows)) >= MIN_LEGS, f"only {len(_legs(rows))} legs"
    assert not _idle(rows)


@pytest.mark.parametrize("hunted", HUNTED)
def test_control_without_the_wake_the_hunted_body_stands_between_legs(hunted, monkeypatch):
    _without_the_wake(monkeypatch)

    assert _idle(_flight(_run(_state(hunted), hunted), hunted))

"""A curious body and a way it knows to be dangerous: it stays, takes a safe place instead, goes again when old news has faded, and does not turn back and forth on a foe at the edge of the price.
(TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE)"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.engine.danger_cost import danger_on_way, priced_dangers
from tests.helpers.scenario import run_scenario
from tests.helpers.staging import at, stage
from tests.mechanic_scenarios.test_a_body_sets_out_for_a_place_it_knows import (
    SEED,
    _alone,
    _compiled,
    _errands,
    _knowing,
    _remembered,
    _sites,
    _standing,
    _subject_and_profile,
    _trace,
)
from tests.mechanic_scenarios.test_a_known_danger_raises_the_price_of_a_way import (
    _enemy,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

LONG, PACED = 800, 200
PACE = 5
LINE_ALONG, LINE_OFF = 6, (5, 6)    # tiles east of the start, and off the straight way: on the price's line, and one beyond it


def _visit_scene(*places: int, enemy: str | None = None):
    body_id, profile = _subject_and_profile("merchant")
    known = tuple(_remembered(n) for n in places)
    steps = [_alone(body_id, profile=profile), _standing(*places), _knowing(body_id, *known)]
    if enemy:
        steps.append(_enemy(enemy))
    return body_id, known, stage(*steps)


def _run(body_id, scene, ticks=LONG):
    return run_scenario(scene(_compiled()), ticks=ticks, seed=SEED, observe=lambda s: s.entities[body_id], trace=_trace(body_id))


def _set_out(run, place):
    """The ticks (rows of the trace) on which the body holds an errand to ``place`` for the first time, one per errand."""
    return [next(i for i, (_, errands, _) in enumerate(run.trace) if len(errands) > n and errands[n][0] == place.place_id)
            for n, (target, _) in enumerate(_errands(run.observed)) if target == place.place_id]


def test_past_a_known_foe_it_sets_out_at_most_twice_and_without_one_at_once():
    body_id, (place,), with_foe = _visit_scene(1, enemy="goblin")
    _, _, without = _visit_scene(1)

    run, control = _run(body_id, with_foe), _run(body_id, without)

    assert _set_out(control, place)[0] < 20, _errands(control.observed)
    assert len(_set_out(run, place)) <= 2, _errands(run.observed)


def test_with_a_second_place_on_a_safe_way_it_goes_there():
    body_id, (first, second), with_foe = _visit_scene(1, 2, enemy="goblin")
    _, _, without = _visit_scene(1, 2)

    run, control = _run(body_id, with_foe), _run(body_id, without)

    assert _errands(control.observed)[0][0] == first.place_id, "control: with no foe the first place is taken"
    assert _errands(run.observed)[0][0] == second.place_id, _errands(run.observed)


def _heard_of_an_attack_near(body_id: int):
    def apply(state):
        x, y = _sites()[0]
        body = state.entities[body_id]
        report = DangerReport(DangerKind.ATTACK, 999_999, (x + LINE_ALONG, y + 1), state.tick, state.tick, DangerSense.HEARD)
        memory = replace(body.cognition.memory, dangers=(report,))
        return replace(state, entities={**state.entities, body_id: replace(body, cognition=replace(body.cognition, memory=memory))})

    return apply


def test_one_old_report_does_not_keep_a_fed_body_home_for_good():
    body_id, (place,), calm = _visit_scene(1)
    told = stage(calm, _heard_of_an_attack_near(body_id))

    run, control = _run(body_id, told), _run(body_id, calm)

    first, unhindered = _set_out(run, place), _set_out(control, place)
    assert first and unhindered and unhindered[0] < first[0], (first, unhindered, _errands(run.observed))


def _pacing_foe(state, foe_id: int, off: int):
    x, y = _sites()[0]
    return at(foe_id, (x + LINE_ALONG, y + off))(state)


def _goal_changes(body_id: int, state):
    """The projects the body turns to, in order, over ``PACED`` ticks in which the foe steps over the price's line and back every ``PACE`` ticks."""
    foe_id = next(i for i in state.entities if i != body_id)
    x, y = _sites()[0]
    open_tiles = {(int(x) + LINE_ALONG, int(y) + off) for off in LINE_OFF}
    ring = {(tx + dx, ty + dy) for tx, ty in open_tiles for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - open_tiles
    state = replace(state, blocked_tiles=set(state.blocked_tiles) | ring)
    turns = []
    for step in range(PACED // PACE):
        state = run_scenario(_pacing_foe(state, foe_id, LINE_OFF[step % 2]), ticks=PACE, seed=SEED, observe=lambda s: s).observed
        current = state.entities[body_id].strategic.current_project_id
        if current != (turns[-1] if turns else None):
            turns.append(current)
    return turns


def test_a_foe_pacing_on_the_line_does_not_turn_it_back_and_forth():
    body_id, (place,), scene = _visit_scene(1, enemy="goblin")
    state = scene(_compiled())
    foe_id = next(i for i in state.entities if i != body_id)
    on_line, beyond = (_pacing_foe(state, foe_id, off) for off in LINE_OFF)
    priced = [bool(danger_on_way(s.entities[body_id], s, priced_dangers(s.entities[body_id], s), place.position)) for s in (on_line, beyond)]
    assert priced == [True, False], "setup: the foe steps over the price's line"

    turns = _goal_changes(body_id, state)

    assert 1 <= len(turns) <= 2, turns

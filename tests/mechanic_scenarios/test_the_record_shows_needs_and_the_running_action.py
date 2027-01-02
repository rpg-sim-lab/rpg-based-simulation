"""TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION: the review record shows hunger and sleep debt in steps, the running action from its first to its
last tick, the occupation as it is now, and the readiness bar as a line a reader can run on.

Real kernel, default flags, the staged meals of ``test_a_meal_takes_time``: a guard and a goblin. The record is read back and held against the state of every tick."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from src.content.blow_settings import full_readiness
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.updates import StateUpdate
from src.engine.blow_time import bar_rate
from src.observability.review_record import ReviewRecord, load_review_settings
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_entity
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios.test_a_meal_takes_time import (
    FOE_ID,
    HUNGRY,
    KINDS,
    SEED,
    _alone,
    _run,
    _subject,
    _with_corpse,
)

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("mechanic_scenario")]


def _states(run):
    return [run.initial_state, *run.trace]


def _whole(who, staged, *, ticks):
    """The state of every tick of a run, the staged one first."""
    return _states(run_scenario(_compiled_of(who, staged), ticks=ticks, seed=SEED, observe=lambda s: s, trace=lambda s: s))


def _compiled_of(who, staged):
    return _run(who, staged, ticks=0).initial_state


def _recorded(tmp_path, states, body_id):
    """The states of one run through the recorder, read back as a reader does: per tick the body's fields, the bar worked out from its line, and what was written."""
    record = ReviewRecord(str(tmp_path), f"needs-{body_id}", load_review_settings())
    for prior, current in zip(states, states[1:]):
        record.observe(prior, current, StateUpdate())
    record.close()
    rows = [json.loads(line) for line in Path(record.file.path).read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["errors"] == 0 and rows[-1]["dropped"] == 0
    full = rows[0]["full_readiness"]
    assert full == full_readiness()
    view, since, frames = {}, None, {}
    for row in rows:
        if row["type"] not in ("key", "tick"):
            continue
        delta = row["bodies"].get(str(body_id), {})
        if "readiness" in delta:
            since = row["t"]
        if row["type"] == "tick":
            assert all(view[name] != value for name, value in delta.items() if name != "readiness"), ("written without a change", row["t"], delta)
        view = {**view, **delta}
        value, gain = view["readiness"]
        bar = value if value >= full else min(value + gain * (row["t"] - since), full)
        frames[row["t"]] = (view, bar, delta if row["type"] == "tick" else None)
    return frames


def _action(record):
    if record is None:
        return None
    return (record.action, record.since_tick, record.until_tick, record.target.sort.value, record.target.number)


def _shown(row):
    if row is None:
        return None
    return (row["action"], row["since_tick"], row["until_tick"], row["target"]["sort"], row["target"]["number"])


def _assert_the_record_follows(frames, states, body_id):
    for state in states:
        body = state.entities[body_id]
        view, bar, _ = frames[state.tick]
        assert bar == pytest.approx(body.combat.readiness, abs=1e-5), ("the bar", state.tick, view["readiness"])
        assert view["hunger"] == int(body.biological.hunger // 5) * 5, state.tick
        assert view["sleep_debt"] == int(body.biological.sleep_debt // 5) * 5, state.tick
        assert _shown(view["action"]) == _action(body.action), state.tick


@pytest.mark.parametrize("who", KINDS)
def test_hunger_rises_in_steps_in_the_record(tmp_path, who):
    states = _whole(who, _alone(who, hunger=44.9), ticks=150)
    body_id = _subject(who)
    frames = _recorded(tmp_path, states, body_id)

    _assert_the_record_follows(frames, states, body_id)
    seen = [frames[s.tick][0]["hunger"] for s in states]
    rises = [later - earlier for earlier, later in zip(seen, seen[1:]) if later > earlier]  # it may find food and eat, which falls
    assert seen[0] == 40 and rises and set(rises) == {5}, seen
    assert any(delta == {} for _, _, delta in frames.values()), "a tick with no change adds nothing for the body"


@pytest.mark.parametrize("who", KINDS)
def test_a_meal_is_recorded_from_its_first_to_its_last_tick_and_hunger_falls_after_it(tmp_path, who):
    states = _whole(who, _alone(who, extra=_with_corpse), ticks=60)
    body_id = _subject(who)
    frames = _recorded(tmp_path, states, body_id)

    _assert_the_record_follows(frames, states, body_id)
    meal = next(s.entities[body_id].action for s in states if s.entities[body_id].action is not None and s.entities[body_id].action.action == "eat")
    held = [s.tick for s in states if _action(s.entities[body_id].action) == _action(meal)]
    assert len(held) >= meal.until_tick - meal.since_tick, ("from its first to its last tick", held, meal)
    assert [t for t in sorted(frames) if _shown(frames[t][0]["action"]) == _action(meal)] == held
    assert all(frames[t][0]["hunger"] >= HUNGRY for t in held)
    assert min(view["hunger"] for t, (view, _, _) in frames.items() if t > held[-1]) < HUNGRY - 10


@pytest.mark.parametrize("who", KINDS)
def test_a_broken_off_meal_ends_in_the_record_at_that_tick_and_the_bar_holds_across_the_blow(tmp_path, who):
    """The control of the meal above. The body is very hungry, so its bar also fills slowly."""
    body_id = _subject(who)
    started = _run(who, _alone(who, extra=_with_corpse), until=lambda s: s.entities[body_id].action is not None)
    mid = started.final_state
    body = mid.entities[body_id]
    x, y = (int(v) for v in body.navigation.position)
    bandit = choosing(make_entity(FOE_ID, kind="human", pos=(float(x - 1), float(y)), hp=200, max_hp=200, atk=90, def_stat=2, readiness=100, attack_range=1,
                                  properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"}), body_id)

    def put(state):
        swinging = replace(bandit, action=ActionRecord("blow", ActionTarget(TargetSort.BODY, body_id), since_tick=state.tick, until_tick=state.tick + 1))
        struck = state.entities[body_id]
        hardy = replace(struck, combat=replace(struck.combat, hp=200, max_hp=200, readiness=40.0))  # a bar that has to fill again
        return replace(state, entities={**state.entities, body_id: hardy, FOE_ID: swinging})

    states = _states(run_scenario(mid, ticks=30, seed=SEED, stage=put, observe=lambda s: s, trace=lambda s: s))
    frames = _recorded(tmp_path, states, body_id)

    _assert_the_record_follows(frames, states, body_id)
    meal = body.action
    stopped = next(s.tick for s in states if _action(s.entities[body_id].action) != _action(meal))
    assert stopped <= meal.until_tick and _shown(frames[stopped][0]["action"]) != _action(meal)
    assert states[-1].entities[body_id].combat.hp < 200
    assert any(bar_rate(s.entities[body_id]) < s.entities[body_id].combat.readiness_speed for s in states), "a slowed stretch"
    assert any(later.entities[body_id].combat.readiness > earlier.entities[body_id].combat.readiness
               for earlier, later in zip(states, states[1:])), "the bar filled again"


@pytest.mark.parametrize("who", KINDS)
def test_a_changed_occupation_shows_from_that_tick(tmp_path, who):
    body_id = _subject(who)
    first = _whole(who, _alone(who), ticks=3)

    def another_role(state):
        body = state.entities[body_id]
        return replace(state, entities={**state.entities, body_id: replace(body, identity=replace(body.identity, occupation="fisher"))})

    later = run_scenario(first[-1], ticks=3, seed=SEED, stage=another_role, observe=lambda s: s, trace=lambda s: s)
    states = [*first, *later.trace]
    frames = _recorded(tmp_path, states, body_id)

    changed_at = later.trace[0].tick
    assert frames[first[-1].tick][0]["occupation"] == first[-1].entities[body_id].identity.occupation != "fisher"
    assert frames[changed_at][0]["occupation"] == "fisher" and frames[changed_at][2]["occupation"] == "fisher"
    assert "occupation" not in frames[later.trace[1].tick][2]

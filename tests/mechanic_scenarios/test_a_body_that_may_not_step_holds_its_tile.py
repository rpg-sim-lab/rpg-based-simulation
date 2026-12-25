"""Kernel scenario: a body that may not step (frozen, stunned, or short of the readiness one step costs) does not step by the yield or the reroute rung, and its
waits are not counted as congestion.

Open arena of the combat-judgement world (goblin and orc). The body under test walks a stored target two tiles east. Its jam is made of copies of itself, so no body
beside it is hostile; the copies are in HOLD, which neither steps nor yields. Tactical decisions are stubbed to a no-op, so only the movement phase moves anyone.
The frozen and stunned rows are staged: nothing in the game creates those effects today. An exhausted walker is one in HOLD, whose step costs a full bar, at 40
readiness: the movement phase routes a body from readiness 10 up, so the fault lives where a step costs more than that. Each row has a control in which a fit body does step.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.movement_modes import MovementMode
from src.core.state import StatusEffectState, TaskComponent
from src.core.strategic import CONGESTION_BLOCKER_ID
from src.core.updates import EntityUpdate
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario, run_with_control

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
GOBLIN, ORC = 1, 2
HERE, EAST, NORTH, SOUTH, WEST = (1.0, 1.0), (2.0, 1.0), (1.0, 0.0), (1.0, 2.0), (0.0, 1.0)
TARGET = (3.0, 1.0)
EXHAUSTED = {"readiness": 40.0, "readiness_speed": 0.0}
SPENT = {"readiness": 0.0, "readiness_speed": 0.0}
FIT = {"readiness": 100.0, "readiness_speed": 10.0}
REFUSALS = {  # combat fields, status effects, the walker's movement mode
    "exhausted": (EXHAUSTED, (), MovementMode.HOLD),
    "frozen": (FIT, ("frozen",), MovementMode.REGROUP),
    "stunned": (FIT, ("stunned",), MovementMode.REGROUP),
}
KINDS = pytest.mark.parametrize("kind", [GOBLIN, ORC], ids=["goblin", "orc"])


@pytest.fixture(autouse=True)
def _no_decisions(monkeypatch):
    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(lambda st, entity, *a, **kw: EntityUpdate(entity_id=entity.id)))


def _body(template, eid, position, *, target=None, mode=MovementMode.HOLD, wait_count=0, combat=FIT, effects=(), hp=100):
    return replace(
        template,
        id=eid,
        task=TaskComponent(work_kind="ENTITY_ACT", payload={}),
        navigation=replace(template.navigation, position=position, target=target, movement_mode=mode, wait_count=wait_count),
        combat=replace(template.combat, hp=hp, max_hp=100, status_effects=tuple(StatusEffectState(kind=k, expires_tick=10_000) for k in effects), **combat),
    )


def _arena(kind, *, walls=(), mover=None, others=()):
    """The body under test at HERE, a HOLD copy of it on every tile of `walls`, and `others` ((tile, fields)) after them."""
    state = empty_inventories(compile_world(WORLD_ID))
    template = state.entities[kind]
    bodies = {kind: _body(template, kind, HERE, **{"target": TARGET, "mode": MovementMode.REGROUP, **(mover or {})})}
    for n, (tile, fields) in enumerate([(t, {}) for t in walls] + list(others)):
        bodies[10 + n] = _body(template, 10 + n, tile, **fields)
    object.__setattr__(state, "entities", bodies)
    return state


def _nav(kind):
    return lambda state: state.entities[kind].navigation


def _run(kind, build, *, ticks, refused_combat, effects):
    def mover(combat, status):
        return lambda state: _with(state, kind, combat, status)

    return run_with_control(
        build, ticks=ticks, observe=_nav(kind),
        stage_treatment=mover(refused_combat, effects), stage_control=mover(FIT, ()),
        check_setup=lambda state, arm: state.entities[kind].navigation.position == HERE,
    )


def _with(state, kind, combat, effects):
    body = state.entities[kind]
    body = replace(body, combat=replace(body.combat, status_effects=tuple(StatusEffectState(kind=k, expires_tick=10_000) for k in effects), **combat))
    object.__setattr__(state, "entities", {**state.entities, kind: body})
    return state


@KINDS
@pytest.mark.parametrize("refusal", list(REFUSALS))
def test_a_refused_body_is_not_rerouted_out_of_a_jam(kind, refusal):
    combat, effects, mode = REFUSALS[refusal]
    run = _run(kind, lambda: _arena(kind, walls=(EAST, NORTH, SOUTH), mover={"wait_count": 2, "mode": mode}), ticks=1, refused_combat=combat, effects=effects)

    assert run.treatment.observed.position == HERE
    assert run.treatment.observed.wait_count == 2
    assert run.control.observed.position == WEST


@KINDS
@pytest.mark.parametrize("refusal", list(REFUSALS))
def test_a_refused_body_does_not_push_past_the_body_on_its_step_tile(kind, refusal):
    """The step tile's body has the lower priority and is free to be displaced: only the mover's own state stops the step."""
    combat, effects, mode = REFUSALS[refusal]
    build = lambda: _arena(kind, walls=(NORTH, SOUTH), mover={"hp": 10, "mode": mode}, others=[(EAST, {"mode": MovementMode.WANDER})])
    run = _run(kind, build, ticks=1, refused_combat=combat, effects=effects)

    assert run.treatment.observed.position == HERE
    assert run.treatment.final_state.entities[12].navigation.position == EAST
    assert run.control.observed.position == EAST
    assert run.control.final_state.entities[12].navigation.position != EAST


@KINDS
@pytest.mark.parametrize("mode, readiness_speed", [(MovementMode.WANDER, 1.0), (MovementMode.HOLD, 10.0)], ids=["wander", "hold"])
def test_a_resting_body_keeps_its_target_and_walks_on(kind, mode, readiness_speed):
    """From 10 readiness: a WANDER step costs 20 and a HOLD step a full bar, so the body is refused for several routed calls before it may step."""
    build = lambda: _arena(kind, mover={"mode": mode, "combat": {"readiness": 10.0, "readiness_speed": readiness_speed}})
    run = run_scenario(build(), ticks=19, observe=_nav(kind), trace=_nav(kind))  # the kernel gives every walker a new target on tick 20

    resting = [n for n in run.trace if n.position == HERE]
    assert len(resting) >= 8
    assert all(n.wait_count == 0 and n.target == TARGET for n in resting)
    assert CONGESTION_BLOCKER_ID not in run.final_state.entities[kind].strategic.blockers
    assert any(n.position == TARGET for n in run.trace)


@KINDS
def test_control_a_body_blocked_on_every_side_still_gives_up(kind):
    run = run_scenario(_arena(kind, walls=(EAST, NORTH, SOUTH, WEST)), ticks=8, observe=_nav(kind), trace=_nav(kind))

    assert max(n.wait_count for n in run.trace) >= 5
    assert run.observed.target is None


def _hostile_of(kind):
    return ORC if kind == GOBLIN else GOBLIN


def _beside_a_hostile(kind, *, walls, hostile_at=EAST, **mover):
    """The mover with a body of the other kind (a real hostile pair) beside it, ready to strike."""
    state = _arena(kind, walls=walls, mover=mover)
    other = compile_world(WORLD_ID).entities[_hostile_of(kind)]
    hostile = _body(other, 20, hostile_at)
    hostile = replace(hostile, combat=replace(hostile.combat, atk=60))
    object.__setattr__(state, "entities", {**state.entities, 20: hostile})
    return state


def _hp(kind):
    return lambda state: state.entities[kind].combat.hp


@KINDS
@pytest.mark.parametrize("combat, mode", [(EXHAUSTED, MovementMode.HOLD), (FIT, MovementMode.REGROUP)], ids=["exhausted", "blocked_by_bodies"])
def test_a_body_that_takes_no_step_is_not_struck_for_stepping(kind, combat, mode):
    """Past the wait count a fit body blocked by bodies gives up its target; no step is taken, so no free swing lands. The control steps away and is struck.
    Only the blocked_by_bodies row proves that rule: the exhausted one returns before any swing is considered, since its wait is not counted."""
    build = lambda: _beside_a_hostile(kind, walls=(NORTH, SOUTH, WEST), wait_count=5, combat=combat, mode=mode)
    run = run_scenario(build(), ticks=1, observe=_hp(kind))
    control = run_scenario(_beside_a_hostile(kind, walls=(NORTH, SOUTH), target=(0.0, 1.0)), ticks=1, observe=_hp(kind))

    assert run.final_state.entities[kind].navigation.position == HERE
    assert run.observed == 100
    assert control.final_state.entities[kind].navigation.position == WEST
    assert control.observed < 100


def _head_on(kind, **mover):
    """The mover at HERE and a copy of it on the next tile, each walking to the far side of the other: the movement phase's mutual swap."""
    return _arena(kind, mover=mover, others=[(EAST, {"mode": MovementMode.REGROUP, "target": WEST})])


@KINDS
@pytest.mark.parametrize("refusal", ["exhausted", "frozen"])
def test_a_refused_body_is_not_moved_by_a_head_on_swap(kind, refusal):
    combat, effects, _ = REFUSALS[refusal]
    combat = SPENT if refusal == "exhausted" else combat  # a body in HOLD never swaps: the swap's exhausted walker is one with no readiness left
    run = _run(kind, lambda: _head_on(kind), ticks=1, refused_combat=combat, effects=effects)

    assert run.treatment.observed.position == HERE
    assert run.control.observed.position == EAST
    assert run.control.final_state.entities[10].navigation.position == HERE


@KINDS
def test_two_resting_bodies_head_on_in_a_corridor_swap_once_rested(kind):
    """The check causes no lasting jam: walls close every other tile, so only the swap gets them past each other."""
    resting = {"readiness": 0.0, "readiness_speed": 1.0}

    def build():
        walls = [(t, {}) for t in (NORTH, SOUTH, WEST, (2.0, 0.0), (2.0, 2.0), (3.0, 1.0))]
        other = (EAST, {"mode": MovementMode.REGROUP, "target": WEST, "combat": resting})
        return _arena(kind, mover={"combat": resting}, others=[other, *walls])

    run = run_scenario(build(), ticks=30, observe=_nav(kind),
                       trace=lambda s: (s.entities[kind].navigation.position, s.entities[10].navigation.position))

    assert run.trace[0] == (HERE, EAST)
    assert (EAST, HERE) in run.trace

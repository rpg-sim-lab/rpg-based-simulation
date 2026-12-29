"""Kernel scenario: a body that may not step (frozen, stunned, or still taking its last step) does not step by the yield or the reroute rung, and its
waits are not counted as congestion.

Open arena of the combat-judgement world (goblin and orc). The body under test walks a stored target two tiles east. Its jam is made of copies of itself, so no body
beside it is hostile; the copies are in HOLD, which neither steps nor yields. Tactical decisions are stubbed to a no-op, so only the movement phase moves anyone.
The frozen and stunned rows are staged: nothing in the game creates those effects today. A body whose next step is not due has ``navigation.step_ready_tick`` ahead of the
clock: that is what the walking clock writes after a step, and nothing else times one. Each row has a control in which a body that is free to step does step.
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
FIT = {"readiness": 100.0, "readiness_speed": 10.0}
DUE_NOW, DUE_SOON, FAR_OFF = 0.0, 10.0, 1000.0  # the tick from which the next step may be taken: at once, during the longer runs, after every run here
REFUSALS = {  # status effects, the tick the walker's next step is due
    "step_not_due": ((), FAR_OFF),
    "frozen": (("frozen",), DUE_NOW),
    "stunned": (("stunned",), DUE_NOW),
}
KINDS = pytest.mark.parametrize("kind", [GOBLIN, ORC], ids=["goblin", "orc"])


@pytest.fixture(autouse=True)
def _no_decisions(monkeypatch):
    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(lambda st, entity, *a, **kw: EntityUpdate(entity_id=entity.id)))


def _body(template, eid, position, *, target=None, mode=MovementMode.HOLD, wait_count=0, due=DUE_NOW, hp=100):
    return replace(
        template,
        id=eid,
        task=TaskComponent(work_kind="ENTITY_ACT", payload={}),
        navigation=replace(template.navigation, position=position, target=target, movement_mode=mode, wait_count=wait_count, step_ready_tick=due),
        combat=replace(template.combat, hp=hp, max_hp=100, status_effects=(), **FIT),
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


def _run(kind, build, *, ticks, refusal):
    def mover(effects, due):
        return lambda state: _with(state, kind, effects, due)

    return run_with_control(
        build, ticks=ticks, observe=_nav(kind),
        stage_treatment=mover(*REFUSALS[refusal]), stage_control=mover((), DUE_NOW),
        check_setup=lambda state, arm: state.entities[kind].navigation.position == HERE,
    )


def _with(state, kind, effects, due):
    body = state.entities[kind]
    body = replace(body, navigation=replace(body.navigation, step_ready_tick=due),
                   combat=replace(body.combat, status_effects=tuple(StatusEffectState(kind=k, expires_tick=10_000) for k in effects)))
    object.__setattr__(state, "entities", {**state.entities, kind: body})
    return state


@KINDS
@pytest.mark.parametrize("refusal", list(REFUSALS))
def test_a_refused_body_is_not_rerouted_out_of_a_jam(kind, refusal):
    run = _run(kind, lambda: _arena(kind, walls=(EAST, NORTH, SOUTH), mover={"wait_count": 2}), ticks=1, refusal=refusal)

    assert run.treatment.observed.position == HERE
    assert run.treatment.observed.wait_count == 2
    assert run.control.observed.position == WEST


@KINDS
@pytest.mark.parametrize("refusal", list(REFUSALS))
def test_a_refused_body_does_not_push_past_the_body_on_its_step_tile(kind, refusal):
    """The step tile's body has the lower priority and is free to be displaced: only the mover's own state stops the step."""
    build = lambda: _arena(kind, walls=(NORTH, SOUTH), mover={"hp": 10}, others=[(EAST, {"mode": MovementMode.WANDER})])
    run = _run(kind, build, ticks=1, refusal=refusal)

    assert run.treatment.observed.position == HERE
    assert run.treatment.final_state.entities[12].navigation.position == EAST
    assert run.control.observed.position == EAST
    assert run.control.final_state.entities[12].navigation.position != EAST


@KINDS
@pytest.mark.parametrize("mode", [MovementMode.WANDER, MovementMode.HOLD], ids=["wander", "hold"])
def test_a_body_whose_step_is_not_due_keeps_its_target_and_walks_on(kind, mode):
    """The next step is due in some ticks, so the body is refused for several routed calls before it may step."""
    run = run_scenario(_arena(kind, mover={"mode": mode, "due": DUE_SOON}), ticks=19, observe=_nav(kind), trace=_nav(kind))  # the kernel gives every walker a new target on tick 20

    waiting = [n for n in run.trace if n.position == HERE]
    assert len(waiting) >= 8
    assert all(n.wait_count == 0 and n.target == TARGET for n in waiting)
    assert CONGESTION_BLOCKER_ID not in run.final_state.entities[kind].strategic.blockers
    assert any(n.position == TARGET for n in run.trace)


@KINDS
def test_control_a_body_blocked_on_every_side_still_gives_up(kind):
    run = run_scenario(_arena(kind, walls=(EAST, NORTH, SOUTH, WEST)), ticks=8, observe=_nav(kind), trace=_nav(kind))

    assert max(n.wait_count for n in run.trace) >= 5
    assert run.observed.target is None
    assert run.observed.position == HERE


def _head_on(kind, **mover):
    """The mover at HERE and a copy of it on the next tile, each walking to the far side of the other: the movement phase's mutual swap."""
    return _arena(kind, mover=mover, others=[(EAST, {"mode": MovementMode.REGROUP, "target": WEST})])


@KINDS
@pytest.mark.parametrize("refusal", ["step_not_due", "frozen"])
def test_a_refused_body_is_not_moved_by_a_head_on_swap(kind, refusal):
    run = _run(kind, lambda: _head_on(kind), ticks=1, refusal=refusal)

    assert run.treatment.observed.position == HERE
    assert run.control.observed.position == EAST
    assert run.control.final_state.entities[10].navigation.position == HERE


@KINDS
def test_two_bodies_head_on_in_a_corridor_swap_once_their_steps_are_due(kind):
    """The check causes no lasting jam: walls close every other tile, so only the swap gets them past each other."""
    def build():
        walls = [(t, {}) for t in (NORTH, SOUTH, WEST, (2.0, 0.0), (2.0, 2.0), (3.0, 1.0))]
        other = (EAST, {"mode": MovementMode.REGROUP, "target": WEST, "due": DUE_SOON})
        return _arena(kind, mover={"due": DUE_SOON}, others=[other, *walls])

    run = run_scenario(build(), ticks=30, observe=_nav(kind),
                       trace=lambda s: (s.entities[kind].navigation.position, s.entities[10].navigation.position))

    assert set(run.trace[:8]) == {(HERE, EAST)}
    assert (EAST, HERE) in run.trace

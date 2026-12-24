"""TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS, through the real kernel with default flags: the goal pass
that ends a goal chooses the next one. Each row has a control with the second choice taken out, which fails it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.config.profiles import PROD_SMALL
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.systems.strategic_systems import goal_end, intelligence
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.mechanic_scenarios.test_decided_flight_holds_and_resolved_goals_do_not_pull import (
    Scene,
    _stage,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

#: Ticks a background body can wait for a goal pass: the work queue's sweep interval under the pinned normal governor.
SWEEP = 5


def _without_the_second_choice(entity: Any, first: Any, *_: Any) -> Any:
    return first


def _goal(entity: Any) -> tuple[str, str] | None:
    """The body's current project as (kind, objective target), or None. Ids carry the tick they were made on, so they are not compared."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if project is None:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return str(project.kind), "" if objective is None else str(objective.target)


def _adopted(update: Any) -> tuple[str, str] | None:
    """The goal ``update`` makes current, as ``_goal`` reads one."""
    project = next((p for p in update.projects_add_or_update if p.id == update.current_project_id_set), None)
    if project is None:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return str(project.kind), "" if objective is None else str(objective.target)


def _run(state: Any, prey_id: int, seed: int, ticks: int) -> list[Any]:
    """The prey after each tick."""
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(seed),
                    flags={"no_frame_pacing": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    bodies = []
    try:
        for _ in range(ticks):
            kernel.tick_once()
            bodies.append(kernel.state.entities[prey_id])
    finally:
        kernel.shutdown()
    return bodies


@pytest.mark.parametrize("second_choice", [True, False], ids=["fix", "control"])
@pytest.mark.parametrize("species,seed", [("small_plant_eater", 43), ("goblin", 42)])
def test_a_body_that_ends_a_goal_takes_the_goal_its_twin_takes_in_the_same_pass(monkeypatch, species: str, seed: int, second_choice: bool) -> None:
    """A hurt body holding a resolved goal, against the same body holding none. Two goal kinds: recovery and stabilising."""
    if not second_choice:
        monkeypatch.setattr(intelligence, "choose_after_end", _without_the_second_choice)

    def bodies(resolved_at: tuple[int, int] | None) -> list[Any]:
        state, prey_id, _ = _stage(species, seed, Scene(gap=6, resolved_at=resolved_at))
        prey = state.entities[prey_id]
        prey = replace(prey, combat=replace(prey.combat, hp=max(1, prey.combat.max_hp // 4)))
        return _run(replace(state, entities={**state.entities, prey_id: prey}), prey_id, seed, 30)

    twin, held = bodies(None), bodies((8, 0))
    ended = next(n for n, body in enumerate(held) if body.strategic.current_project_id != "p1")

    assert _goal(twin[ended]) is not None, "setup: the twin holds a goal on the tick the held body ends its own"
    assert (_goal(held[ended]) == _goal(twin[ended])) is second_choice, f"tick {ended}: held {_goal(held[ended])}, twin {_goal(twin[ended])}"


@pytest.mark.parametrize("second_choice", [True, False], ids=["fix", "control"])
@pytest.mark.parametrize("seed", [42, 43, 49])
def test_a_held_body_served_before_its_twin_takes_what_a_body_with_no_goal_would(monkeypatch, seed: int, second_choice: bool) -> None:
    """The three A4 rows where the two arms part on queue order alone: the resolved goal puts the held body in the work queue at once, the twin waits
    for its sweep. The finished target lies north and the town west. The control fails the adoption assert on seeds 42 and 43; on seed 49 a body with
    no goal takes nothing there, so both sides of that assert are None with or without the second choice."""
    real = goal_end.choose_after_end if second_choice else _without_the_second_choice
    sweeps: set[int] = set()
    served: list[tuple[int, int]] = []
    ends: list[tuple[Any, Any]] = []
    prey_id = None
    build = intelligence.StrategicWorkQueue.build

    def watched_build(state, *args, **kwargs):
        ids = build(state, *args, **kwargs)
        sweeps.add(kwargs["sweep_interval"])
        if prey_id in ids:
            served.append((state.tick, prey_id))
        return ids

    def watched_choose(entity, first, state, evaluate):
        out = real(entity, first, state, evaluate)
        if entity.id == prey_id and entity.strategic.current_project_id == "p1" and first.current_project_id_set == "":
            view = goal_end.goal_pass_view(entity, first)
            bare = replace(view, strategic=replace(view.strategic, projects={}, current_project_id=None, current_objective_id=None))
            alone = evaluate(replace(state, entities={**state.entities, bare.id: bare}), bare)
            ends.append((_adopted(out), _adopted(alone)))
        return out

    monkeypatch.setattr(intelligence.StrategicWorkQueue, "build", staticmethod(watched_build))
    monkeypatch.setattr(intelligence, "choose_after_end", watched_choose)

    def arm(resolved_at: tuple[int, int] | None) -> tuple[int, list[Any], tuple[float, float]]:
        nonlocal prey_id
        state, prey_id, _ = _stage("goblin", seed, Scene(gap=40, carried=True, resolved_at=resolved_at))
        served.clear()
        start = state.entities[prey_id].navigation.position
        bodies = _run(state, prey_id, seed, 30)
        return served[0][0], bodies, start

    twin_first, _, _ = arm(None)
    held_first, held, start = arm((0, 8))
    finished = (start[0], start[1] + 8.0)

    assert sweeps == {SWEEP}, f"the stated sweep interval is not the queue's: {sweeps}"
    assert held_first <= twin_first < SWEEP, f"first served: held {held_first}, twin {twin_first}"
    assert all(body.navigation.target != finished for body in held), "the held body took a step made for its finished target"
    assert len(ends) == 1, f"setup: the held body ends its goal in one goal pass, within the run: {ends}"
    taken, alone = ends[0]
    assert (alone is not None) is (seed != 49), f"setup: what a body with no goal adopts there: {alone}"
    assert taken == (alone if second_choice else None), f"held adopts {taken}, a body with no goal adopts {alone}"

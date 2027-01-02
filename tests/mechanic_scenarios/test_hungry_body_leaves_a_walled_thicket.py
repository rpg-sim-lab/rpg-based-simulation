"""A hungry body that cannot reach the nearest food it knows gives up on it and eats at the next one, through the real kernel (SURV-06, SURV-07; the give-up memory, divergence 2.220).

World: the broke worker of `test_forage_loop_wild_food` (no inn, no paid work), at the edge of the near forest, remembering two berry thickets: a near one and an open one farther off. Setup only; nothing is forced per tick.
The near thicket walled all round is the case; the near thicket open is the control. With one walled thicket and nothing else the body past the starving line tries it again although four give-ups closed it.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import List, Optional, Tuple

import pytest

from src.config.profiles import PROD_SMALL
from src.content.blocker_settings import access_giveup_limit
from src.content.navigation_experience_settings import navigation_experience_settings
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace
from src.core.state import AuthoritativeState
from src.core.strategic import GoalKind
from src.engine.kernel import Kernel
from src.engine.known_places import node_sign, with_known_places
from src.engine.starvation import STARVING_LINE
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world
from tests.mechanic_scenarios.test_forage_loop_wild_food import (
    FOOD_KIND,
    SEED,
    WORLD,
    _carried,
    _stage,
)

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("scenario")]

NEAR = (85.0, 31.0)  # 6 tiles from the worker's start
FAR = (85.0, 13.0)  # 12 tiles, the other way
WINDOW = 700


@dataclass
class Trace:
    """What one run showed of the body and its two thickets."""

    ate: int = 0  # meals from the bag
    gathered_near: int = 0
    gathered_far: int = 0
    walks_to_near: List[tuple] = field(default_factory=list)  # (tick, hunger) each time a hunger walk to the near thicket begins
    closed_at: Optional[int] = None  # the tick a hunger record first counted the limit of give-ups
    given_up_at_near: int = 0  # the most give-ups one record of hunger at the near thicket counted


def _scene(*, walled: bool, with_far: bool = True, hunger: float = 70.0) -> Tuple[AuthoritativeState, int, List[int]]:
    state, worker_id = _stage(compile_world(WORLD, SEED), wild_food=False)
    patch = next(n for n in compile_world(WORLD, SEED).resource_nodes.values() if n.kind == FOOD_KIND)
    spots = (NEAR, FAR) if with_far else (NEAR,)
    ids = [max(state.resource_nodes) + 1 + i for i in range(len(spots))]
    nodes = {i: replace(patch, id=i, position=p, remaining_charges=patch.max_charges, cooldown_remaining=0) for i, p in zip(ids, spots)}
    worker = state.entities[worker_id]
    taken = {(int(b.position[0]), int(b.position[1])) for b in state.buildings.values()} | set(state.blocked_tiles)
    assert not taken & {(int(x), int(y)) for x, y in spots}, "a thicket stands on a building or a blocked tile"
    worker = replace(worker, biological=replace(worker.biological, hunger=hunger, sleep_debt=0.0))
    settings = perception_settings()
    worker = with_known_places(worker, [KnownPlace(f"node:{i}", n.kind, n.position, state.tick, node_sign(n, settings)) for i, n in nodes.items()], 32)
    blocked = set(state.blocked_tiles)
    if walled:
        x, y = int(NEAR[0]), int(NEAR[1])
        blocked |= {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {(x, y)}
    return replace(state, entities={worker_id: worker}, resource_nodes={**state.resource_nodes, **nodes}, blocked_tiles=blocked), worker_id, ids


def _run(state: AuthoritativeState, worker_id: int, ids: List[int], ticks: int = WINDOW) -> Trace:
    trace, walking, carried = Trace(), False, 0
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True}, governor=PinnedNormalGovernor())
    try:
        for _ in range(ticks):
            before = kernel._state
            kernel.tick_once()
            now = kernel._state
            worker = now.entities[worker_id]
            bag = _carried(worker)
            if bag < carried:
                trace.ate += 1
            elif bag > carried:
                taken = [i for i in ids if now.resource_nodes[i].remaining_charges < before.resource_nodes[i].remaining_charges]
                trace.gathered_near += ids[0] in taken
                trace.gathered_far += ids[-1] in taken and ids[-1] != ids[0]
            carried = bag
            strategic = worker.strategic
            project = strategic.projects.get(strategic.current_project_id or "")
            step = None if project is None or project.kind != GoalKind.HUNGER else next((o for o in project.objectives if o.id == project.active_objective_id), None)
            heads = step is not None and step.target == str(ids[0])
            if heads and not walking:
                trace.walks_to_near.append((now.tick, round(worker.biological.hunger, 1)))
            walking = heads
            trace.given_up_at_near = max([trace.given_up_at_near, *(r.project_giveups for r in worker.cognition.memory.navigation.records if r.purpose.project_kind == GoalKind.HUNGER.value and abs(r.target_tile[0] - NEAR[0]) <= 1 and abs(r.target_tile[1] - NEAR[1]) <= 1)])
            if trace.closed_at is None and any(r.purpose.project_kind == GoalKind.HUNGER.value and r.project_giveups >= access_giveup_limit() for r in worker.cognition.memory.navigation.records):
                trace.closed_at = now.tick
    finally:
        kernel.shutdown()
    return trace


@pytest.mark.slow
def test_a_walled_thicket_is_given_up_on_and_the_body_eats_at_the_open_one_farther_off() -> None:
    """On the base the body never eats: it goes back to the walled one."""
    trace = _run(*_scene(walled=True))
    print(trace)
    assert trace.walks_to_near, "setup: the body never set out for the near thicket"
    assert trace.gathered_near == 0
    assert trace.gathered_far >= 1 and trace.ate >= 1, f"the body never ate from the open thicket: {trace}"


@pytest.mark.slow
def test_control_with_the_near_thicket_open_the_body_eats_there() -> None:
    """The same scene without the ring."""
    trace = _run(*_scene(walled=False))
    print(trace)
    assert trace.gathered_near >= 1 and trace.ate >= 1, f"the body never ate from the near thicket: {trace}"


@pytest.mark.slow
def test_a_starving_body_eats_at_the_open_thicket_though_the_walled_one_is_nearer() -> None:
    """A body past the starving line from the start: a place it gave up on ranks after every place it did not give up on."""
    trace = _run(*_scene(walled=True, hunger=STARVING_LINE + 1.0))
    print(trace)
    assert trace.walks_to_near, "setup: the body never set out for the near thicket"
    assert trace.gathered_far >= 1 and trace.ate >= 1, f"the starving body never ate from the open thicket: {trace}"
    assert trace.given_up_at_near == 1, f"it took the walled thicket up again while the open one was there: {trace}"


@pytest.mark.slow
def test_a_starving_body_tries_the_walled_thicket_again_while_it_is_still_closed() -> None:
    """A severe need the place serves reopens it inside the long window."""
    trace = _run(*_scene(walled=True, with_far=False))
    print(trace)
    assert trace.gathered_near == 0
    assert trace.closed_at is not None, f"setup: the thicket never counted the limit of give-ups: {trace}"
    end = trace.closed_at + navigation_experience_settings().closed_place_ticks
    assert not [t for t, hunger in trace.walks_to_near if trace.closed_at < t < end and hunger < STARVING_LINE], f"the closed thicket was taken up short of the line: {trace}"
    assert [t for t, hunger in trace.walks_to_near if trace.closed_at < t < end and hunger >= STARVING_LINE], f"past the line it did not try the closed thicket again: {trace}"

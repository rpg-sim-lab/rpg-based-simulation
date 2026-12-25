"""The age of a hit when the scheduler first sees it is one tick (owner #1093 7652092887): through the real kernel, a collapsed body struck by a neighbour is woken on the tick after each blow, and no other."""
from __future__ import annotations

from dataclasses import replace

import pytest

pytestmark = pytest.mark.integration

SLEEPER, STRIKER, TICKS = 1, 2, 80


def test_each_blow_wakes_the_sleeper_on_the_following_tick_only(monkeypatch):
    from src.config.profiles import PROD_SMALL
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction
    from src.core.state import AuthoritativeState, TaskComponent
    from src.engine import scheduler
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.engine.sleep_debt import COLLAPSE_FLAG
    from src.platform.rng import DeterministicRNG
    from tests.helpers.clock import DAY_WORLD_TIME
    from tests.helpers.kernel_pinning import PinnedNormalGovernor

    sleeper = (V2EntityBuilder(SLEEPER).kind("human").location(10.0, 10.0).identity(faction=Faction.HERO_GUILD).combat(hp=100000, max_hp=100000, alive=True, readiness=0.0)
               .lifecycle(active=True).biological(hunger=0.0, sleep_debt=100.0).build())
    sleeper = replace(sleeper, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True}))
    striker = (V2EntityBuilder(STRIKER).kind("wolf").location(11.0, 10.0).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True, readiness=100.0)
               .lifecycle(active=True).build())
    # the blow is staged as the striker's own task: whether a wolf chooses to attack a sleeper is not what this test is about
    striker = replace(striker, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": SLEEPER}))
    state = AuthoritativeState(tick=1, seed=42, entities={SLEEPER: sleeper, STRIKER: striker}, world_time=DAY_WORLD_TIME)

    asked, original = [], scheduler.wakes_now   # the check itself; the brain also runs the tick after it, for the step

    def recording(ent, tick):
        woke = original(ent, tick)
        asked.append((tick, ent.combat.last_hit_tick, woke))
        return woke

    monkeypatch.setattr(scheduler, "wakes_now", recording)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(42), flags={"audit_mode": True, "no_frame_pacing": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    try:
        for _ in range(TICKS):
            kernel.tick_once()
    finally:
        kernel.shutdown()

    hits = {hit for _, hit, _ in asked if hit is not None}
    assert hits, "non-vacuity: the striker never landed a blow"
    assert {tick for tick, _, woke in asked if woke} == {hit + 1 for hit in hits if hit + 1 <= asked[-1][0]}


def test_a_blow_gets_a_sleeper_below_the_collapse_line_up():
    from src.config.profiles import PROD_SMALL
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction
    from src.core.state import AuthoritativeState, TaskComponent
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from tests.helpers.clock import DAY_WORLD_TIME
    from tests.helpers.kernel_pinning import PinnedNormalGovernor

    sleeper = (V2EntityBuilder(SLEEPER).kind("human").location(10.0, 10.0).identity(faction=Faction.HERO_GUILD).combat(hp=100000, max_hp=100000, alive=True, readiness=0.0)
               .lifecycle(active=True).biological(hunger=0.0, sleep_debt=50.0).build())
    sleeper = replace(sleeper, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST", "reason": "REST_IN_PLACE"}))
    striker = (V2EntityBuilder(STRIKER).kind("wolf").location(11.0, 10.0).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True, readiness=100.0)
               .lifecycle(active=True).build())
    striker = replace(striker, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": SLEEPER}))
    state = AuthoritativeState(tick=1, seed=42, entities={SLEEPER: sleeper, STRIKER: striker}, world_time=DAY_WORLD_TIME)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(42), flags={"audit_mode": True, "no_frame_pacing": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    actions, hit = {}, None
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            body = kernel.state.entities[SLEEPER]
            actions[kernel.state.tick] = body.task.payload.get("action")
            if hit is None:
                hit = body.combat.last_hit_tick
            if hit is not None and kernel.state.tick >= hit + 2:
                break
    finally:
        kernel.shutdown()

    assert hit is not None, "non-vacuity: the striker never landed a blow"
    assert actions[hit + 1] == "REST", "non-vacuity: the sleeper was still asleep when the blow landed"
    assert actions[hit + 2] not in ("REST", "SLEEP")

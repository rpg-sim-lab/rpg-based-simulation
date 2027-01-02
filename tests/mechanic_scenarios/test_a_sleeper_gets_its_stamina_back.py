"""TCK-20261229-WORK-COSTS-STAMINA, through the real kernel with default flags: sleep takes the readiness bar at every execution, and that is no time between two blows.
A collapsed body with little stamina has clearly more when it wakes. Control: the same run with the question not told that the body sleeps."""
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import TaskComponent
from src.engine import action_apply, apply
from src.engine.sleep_debt import COLLAPSE_FLAG, is_asleep
from tests.helpers.entities import make_state
from tests.helpers.scenario import scenario_kernel

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

START, EARLY, LIMIT = 5.0, 40, 1500


def _sleep(kind: str) -> tuple:
    """(stamina after EARLY ticks of sleep, stamina at the first tick it no longer sleeps, that tick) of a collapsed body."""
    body = (V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100, alive=True, readiness=0.0)
            .lifecycle(active=True).biological(hunger=0.0, sleep_debt=100.0).build())
    body = replace(body, stamina=replace(body.stamina, current=START),
                   task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True}))
    kernel = scenario_kernel(make_state(entities=[body], tick=1, seed=42, world_time=1200), seed=42)
    try:
        early = None
        for tick in range(1, LIMIT + 1):
            kernel.tick_once()
            now = kernel.state.entities[1]
            if tick == EARLY:
                assert is_asleep(now)
                early = now.stamina.current
            if not is_asleep(now):
                return early, now.stamina.current, tick
        raise AssertionError(f"still asleep after {LIMIT} ticks")
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ("human", "goblin"))
def test_a_collapsed_body_has_clearly_more_stamina_for_its_sleep(kind, monkeypatch):
    early, woken, ticks = _sleep(kind)
    monkeypatch.setattr(apply, "stamina_comes_back", lambda record, bar, _asleep: action_apply.stamina_comes_back(record, bar, False))
    control_early, control_woken, _ = _sleep(kind)
    seen = (early, woken, ticks, control_early, control_woken)

    assert woken >= START + 50.0, seen
    assert early >= control_early + 15.0, seen  # a very long sleep may fill the pool in the control too, on the ticks the bar is full

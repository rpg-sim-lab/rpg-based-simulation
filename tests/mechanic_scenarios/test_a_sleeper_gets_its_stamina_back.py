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

START, LIMIT = 5.0, 1500


def _on_waking(kind: str) -> float:
    """The stamina of a collapsed body at the first tick it no longer sleeps."""
    body = (V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100, alive=True, readiness=0.0)
            .lifecycle(active=True).biological(hunger=0.0, sleep_debt=100.0).build())
    body = replace(body, stamina=replace(body.stamina, current=START),
                   task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True}))
    kernel = scenario_kernel(make_state(entities=[body], tick=1, seed=42, world_time=1200), seed=42)
    try:
        for _ in range(LIMIT):
            kernel.tick_once()
            now = kernel.state.entities[1]
            if not is_asleep(now):
                return now.stamina.current
        raise AssertionError(f"still asleep after {LIMIT} ticks")
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ("human", "goblin"))
def test_a_collapsed_body_wakes_with_clearly_more_stamina(kind, monkeypatch):
    woken = _on_waking(kind)
    monkeypatch.setattr(apply, "stamina_comes_back", lambda record, bar, _asleep: action_apply.stamina_comes_back(record, bar, False))
    control = _on_waking(kind)

    assert woken >= START + 50.0, woken
    assert control < woken - 40.0, (control, woken)

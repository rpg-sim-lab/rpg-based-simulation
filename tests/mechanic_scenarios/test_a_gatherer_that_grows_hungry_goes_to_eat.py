"""Real kernel: a body that gathers one thing after another becomes hungry and goes to eat, although nothing hits it (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

It carries its food. Only its first request is written by hand; after that it decides for itself whenever a piece of work ends: to gather on, or to eat."""
from dataclasses import replace

import pytest

from src.core.models.inventory import ItemStack
from tests.mechanic_scenarios import test_a_body_at_work_through_the_kernel as work
from tests.mechanic_scenarios import test_gathering_takes_the_rows_ticks as gather

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("integration")]

FOOD = "raw_meat"
TICKS = 200


def _carried(state, item_id: str) -> int:
    return sum(s.quantity for s in state.entities[1].inventory.items if s.item_id == item_id)


def _run(kind: str, *, hunger: float) -> tuple:
    """(things brought in, pieces of food eaten, the first ticks once hungry) of a gatherer with that hunger at the start."""
    state = gather._scene(kind)
    one = state.entities[1]
    one = replace(one, biological=replace(one.biological, hunger=hunger), inventory=replace(one.inventory, items=[ItemStack(item_id=FOOD, quantity=3)]))
    node = replace(state.resource_nodes[gather.NODE_ID], remaining_charges=50, max_charges=50)
    kernel = work._kernel(replace(state, entities={1: one}, resource_nodes={gather.NODE_ID: node}))
    trace = []
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            now = kernel.state.entities[1]
            if kernel.state.tick >= 121 and len(trace) < 6:
                held = now.task.held_intent
                trace.append((kernel.state.tick, now.navigation.position[1], now.navigation.target[1], sum(s.quantity for s in now.inventory.items if s.item_id == FOOD),
                              None if held is None else held.action.value, str(now.navigation.last_failure_reason), dict(now.task.payload)))
        return work._wood(kernel.state), 3 - _carried(kernel.state, FOOD), trace
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", gather.KINDS)
def test_a_gatherer_that_becomes_hungry_goes_to_eat(kind):
    wood, eaten, trace = _run(kind, hunger=35.0)
    control_wood, control_eaten, _ = _run(kind, hunger=0.0)

    assert eaten >= 1 and wood >= 1, f"it gathered, grew hungry and ate; once hungry: {trace}"
    assert control_eaten == 0 and control_wood >= 5, "never hungry, it goes on gathering"

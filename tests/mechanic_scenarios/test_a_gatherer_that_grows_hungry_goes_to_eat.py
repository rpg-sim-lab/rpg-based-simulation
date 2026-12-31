"""Real kernel: a body that gathers one thing after another becomes hungry and goes to eat, although nothing hits it (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

It carries its food. STAGED: after each thing brought in the next request is written between two ticks, for as long as the body's plan is not its hunger."""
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
    """(things brought in, pieces of food eaten) of a gatherer with that hunger at the start."""
    state = gather._scene(kind)
    one = state.entities[1]
    one = replace(one, biological=replace(one.biological, hunger=hunger), inventory=replace(one.inventory, items=[ItemStack(item_id=FOOD, quantity=3)]))
    node = replace(state.resource_nodes[gather.NODE_ID], remaining_charges=50, max_charges=50)
    kernel = work._kernel(replace(state, entities={1: one}, resource_nodes={gather.NODE_ID: node}))
    request = one.task
    try:
        seen = None
        for n in range(TICKS):
            kernel.tick_once()
            body = kernel.state.entities[1]
            plan = body.strategic.projects.get(body.strategic.current_project_id or "")
            key = (body.action, getattr(plan, "kind", None), body.biological.hunger >= 40, body.biological.hunger >= 57, body.task.payload.get("action"))
            if hunger and key != seen:
                seen = key
                print("TRACE", n, round(body.biological.hunger, 1), getattr(plan, "score", None), key)
            if body.action is None and body.task.payload.get("action") != "EAT" and (plan is None or plan.kind != "hunger"):
                work._change(kernel, task=request)
        return work._wood(kernel.state), 3 - _carried(kernel.state, FOOD)
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", gather.KINDS)
def test_a_gatherer_that_becomes_hungry_goes_to_eat(kind):
    wood, eaten = _run(kind, hunger=35.0)
    control_wood, control_eaten = _run(kind, hunger=0.0)

    assert eaten >= 1 and wood >= 1, "it gathered, grew hungry and ate"
    assert control_eaten == 0 and control_wood >= 5, "never hungry, it goes on gathering"

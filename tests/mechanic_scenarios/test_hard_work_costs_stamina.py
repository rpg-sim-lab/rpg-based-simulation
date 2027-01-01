"""TCK-20261229-WORK-COSTS-STAMINA: heavy harvest and the paid shift take the row's stamina a tick, and none comes back while they run. Real kernel, default flags."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.actions import action_row
from tests.mechanic_scenarios import test_a_shift_stopped_halfway_pays_its_part as shift
from tests.mechanic_scenarios import test_gathering_takes_the_rows_ticks as gather
from tests.mechanic_scenarios.test_a_body_at_work_through_the_kernel import (
    _kernel,
    _wood,
)


def _tired(state, current: float):
    body = state.entities[1]
    return replace(state, entities={**state.entities, 1: replace(body, stamina=replace(body.stamina, current=current))})


def _shift_end(species: str) -> tuple:
    """(stamina, coin, ticks) of a body that starts a shift with a full pool and works it to the end."""
    kernel = shift._kernel(shift._state(species))
    try:
        record = shift._started(kernel)
        length = record.until_tick - record.since_tick + 1
        for _ in range(length + 5):
            kernel.tick_once()
            if kernel.state.entities[1].action is None:
                break
        body = kernel.state.entities[1]
        return body.stamina.current, body.inventory.gold, length
    finally:
        kernel.shutdown()


def _harvest_end(kind: str) -> tuple:
    """(stamina, ticks of the run) of a body at half its pool when its wood is in the bag."""
    kernel = _kernel(_tired(gather._scene(kind), 50.0))
    try:
        for n in range(1, gather.TICKS + 5):
            kernel.tick_once()
            if _wood(kernel.state):
                return kernel.state.entities[1].stamina.current, n
        raise AssertionError("nothing came in")
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", shift.KINDS)
def test_a_full_shift_costs_its_price_for_every_tick_and_pays_the_wage(species):
    stamina, gold, length = _shift_end(species)
    price = action_row("paid_shift").stamina_per_tick

    assert price > 0
    assert stamina == pytest.approx(100.0 - price * length)
    assert gold > 0


@pytest.mark.parametrize("kind", gather.KINDS)
def test_a_heavy_harvest_costs_its_price_for_every_tick_and_brings_the_goods(kind):
    stamina, ticks = _harvest_end(kind)
    price = action_row("harvest_heavy").stamina_per_tick

    assert price > 0
    assert stamina == pytest.approx(50.0 - price * ticks)

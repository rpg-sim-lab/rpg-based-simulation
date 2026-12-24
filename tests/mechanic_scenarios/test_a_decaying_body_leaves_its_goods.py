"""A wolf eats at a dead body that also holds coin and wood, and the body decays, through the real kernel with default flags (EXCH-02).

The body's decay tick is set before, on and after the first meal. Coin and wood never change in number, and lie on the ground once the body is gone. The control
is the same scene with a body that does not decay: its goods stay on it."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, CorpseState, ItemStack
from src.core.treasury import total_coin
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("scenario")]

SEED, TICKS, BODY, NEVER = 42, 20, 1000051, 5000


def _run(decay_tick):
    """(per tick: (coin, wood, meat) in the whole world, the end state)."""
    wolf = V2EntityBuilder(1).kind("wolf").properties({"species_id": "wolf", "faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"}).location(5.0, 5.0).build()
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=85.0))
    body = CorpseState(id=BODY, original_entity_id=51, position=(5.0, 6.0), items=[ItemStack("raw_meat", 3), ItemStack("wood", 2)], decay_tick=decay_tick, gold=7)
    kernel = Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=SEED, entities={1: wolf}, corpses={BODY: body}), rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True, "no_replay": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    totals = {}
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            state = kernel._state
            stacks = [s for c in state.corpses.values() for s in c.items] + [s for g in state.ground_items.values() for s in g.stack()] \
                + [s for e in state.entities.values() for s in e.inventory.items]
            totals[state.tick] = (total_coin(state), *(sum(s.quantity for s in stacks if s.item_id == item) for item in ("wood", "raw_meat")))
        return totals, kernel._state
    finally:
        kernel.shutdown()


@pytest.fixture(scope="module")
def first_meal():
    totals, end = _run(NEVER)
    assert BODY in end.corpses and end.corpses[BODY].gold == 7 and not end.ground_items, "control: a body that does not decay keeps its goods"
    return next(tick for tick, (_coin, _wood, meat) in totals.items() if meat < 3)


@pytest.mark.parametrize("offset", [-1, 0, 1], ids=["before_the_meal", "on_the_meal_tick", "after_the_meal"])
def test_coin_and_wood_are_the_same_every_tick_and_end_on_the_ground(first_meal, offset):
    totals, end = _run(first_meal + offset)
    assert {(coin, wood) for coin, wood, _meat in totals.values()} == {(7, 2)}, totals
    assert not end.corpses
    assert sorted((g.item_id, g.quantity, g.gold, g.position) for g in end.ground_items.values()) == [("", 0, 7, (5.0, 6.0)), ("wood", 2, 0, (5.0, 6.0))]

"""A hungry wolf kills a badly hurt shopkeeper, and a strong guard who heard of it comes and stands next to the wolf, through the real kernel with default flags.

The guard judges it can beat the wolf, and its goal names the wolf, but tactics gives the pair no relation and it never strikes
(TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING). The control is an orc in the wolf's place: the same guard strikes it."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import judge_power
from src.platform.rng import DeterministicRNG
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED, TICKS = 42, 45
HUNTING_HUNGER = 40.0  # from here on a person may hunt a wolf as food, which is another reason to strike
ATTACKER, SHOPKEEPER, GUARD = 1, 2, 3
WOLF = {"kind": "wolf", "hp": 45, "atk": 12, "def_stat": 2, "properties": {"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"}}
ORC = {"kind": "orc", "hp": 150, "atk": 18, "def_stat": 5, "properties": {"faction_id": "orc_clan", "archetype_id": "orc_brute"}}


def _body(body_id, x, hp, max_hp, **stats):
    return make_entity(body_id, pos=(x, 0.0), hp=hp, max_hp=max_hp, readiness=100, attack_range=1, **stats)


def _run(attacker):
    """(ticks on which the guard stood next to the living attacker, who hit the attacker, whether the shopkeeper died, whether the guard judged it could win, the guard's highest hunger)."""
    beast = _body(ATTACKER, 19.0, max_hp=attacker["hp"], **attacker)
    if attacker is WOLF:
        beast = replace(beast, biological=replace(beast.biological, hunger=85.0))  # a wolf attacks a person only when hungry
    town = {"faction_id": "town_council"}
    shopkeeper = _body(SHOPKEEPER, 20.0, 12, 100, kind="human", atk=10, def_stat=0, properties={**town, "archetype_id": "village_worker"})
    guard = _body(GUARD, 32.0, 300, 300, kind="human", atk=60, def_stat=15, properties={**town, "archetype_id": "frontier_guard"})
    guard = replace(guard, biological=replace(guard.biological, hunger=0.0))
    world = make_state(entities=[beast, shopkeeper, guard], tick=1, seed=SEED, world_time=1200)
    can_win = judge_power(guard, beast, world).can_overcome
    kernel = Kernel(profile=PROD_SMALL, state=world, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    beside, hit_by, hunger = [], set(), 0.0
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            bodies = kernel._state.entities
            attacker_now, guard_now = bodies[ATTACKER], bodies[GUARD]
            hunger = max(hunger, guard_now.biological.hunger)
            if attacker_now.combat.last_attacker_id is not None:
                hit_by.add(attacker_now.combat.last_attacker_id)
            gap = sum(abs(a - b) for a, b in zip(attacker_now.navigation.position, guard_now.navigation.position))
            if attacker_now.combat.alive and guard_now.combat.alive and gap == 1:
                beside.append(kernel._state.tick)
        return beside, hit_by, not kernel._state.entities[SHOPKEEPER].combat.alive, can_win, hunger
    finally:
        kernel.shutdown()


def _scene(attacker):
    """`_run`, after checking that the scene really is the one described. `pytest.fail` is not an AssertionError, so a broken setup never counts as the expected failure below."""
    beside, hit_by, shopkeeper_dead, can_win, hunger = _run(attacker)
    if not (can_win and shopkeeper_dead and beside and hunger < HUNTING_HUNGER):
        pytest.fail(f"the scene is not set up: guard can win {can_win}, shopkeeper killed {shopkeeper_dead}, ticks next to the living attacker {beside}, guard hunger up to {hunger}")
    return hit_by


def test_the_guard_strikes_an_orc_that_killed_its_neighbour():
    assert GUARD in _scene(ORC)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING: tactics gives a person and a wild creature no relation; waits for the CONFLICT-03 amendment")
def test_the_guard_strikes_a_wolf_that_killed_its_neighbour():
    assert GUARD in _scene(WOLF)

"""An orc brute hits a shopkeeper in town and the guards in earshot come, through the real kernel
(TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, step A).

Nothing forces a guard: it hears or sees, holds a report, and its own scoring decides."""
import pytest

from src.config.profiles import PROD_SMALL
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import judge_power
from src.platform.rng import DeterministicRNG
from tests.helpers.entities import make_entity, make_state

SEED = 42
ATTACKER, SHOPKEEPER, NEAR, MID, FAR = 1, 2, 3, 4, 5
START = {ATTACKER: 0, SHOPKEEPER: 1, NEAR: 13, MID: 16, FAR: 40}


def _body(i, kind, faction, archetype, hp, atk, def_stat):
    return make_entity(i, kind=kind, pos=(float(START[i]), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _world():
    """Each body carries its archetype's compiled numbers."""
    entities = [
        _body(ATTACKER, "orc", "orc_clan", "orc_brute", 150, 18, 5),
        _body(SHOPKEEPER, "human", "town_council", "village_worker", 100, 10, 0),
        *(_body(i, "human", "town_council", "frontier_guard", 120, 12, 4) for i in (NEAR, MID, FAR)),
    ]
    return make_state(entities=entities, tick=1, seed=SEED, world_time=1200)


def _run(ticks: int = 40):
    kernel = Kernel(profile=PROD_SMALL, state=_world(), rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor())
    first, closest, reported = {}, {}, {}
    try:
        for _ in range(ticks):
            kernel.tick_once()
            for i, entity in kernel._state.entities.items():
                if entity.cognition.memory.dangers:
                    first.setdefault(i, entity.cognition.memory.dangers[0])
                    reported.setdefault(i, set()).update(d.affected_id for d in entity.cognition.memory.dangers)
                closest[i] = min(closest.get(i, entity.navigation.position[0]), entity.navigation.position[0])
        shopkeeper = kernel._state.entities[SHOPKEEPER].combat
    finally:
        kernel.shutdown()
    return first, closest, reported, (shopkeeper.alive, shopkeeper.hp, shopkeeper.last_attacker_id)


def test_guards_in_earshot_hold_a_report_and_walk_towards_it_and_a_far_one_does_not():
    state = _world()
    assert judge_power(state.entities[ATTACKER], state.entities[SHOPKEEPER], state).can_overcome, "the attacker must judge it can beat the shopkeeper, or it never starts the fight"

    first, closest, reported, (alive, hp, last_attacker) = _run()

    assert alive and hp < 100 and last_attacker == ATTACKER, "the attacker must really hit the shopkeeper, or this scenario shows nothing"
    assert {NEAR, MID} <= set(first), "the guards within earshot must learn of the attack"
    assert SHOPKEEPER in reported[NEAR] and SHOPKEEPER in reported[MID], "the report must be about the shopkeeper being attacked"
    assert FAR not in first
    assert ATTACKER not in first and SHOPKEEPER not in first
    assert closest[NEAR] < START[NEAR] and closest[MID] < START[MID]


def test_the_answer_is_deterministic():
    assert _run() == _run()

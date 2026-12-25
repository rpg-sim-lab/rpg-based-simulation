"""Through the real kernel: the same attacker with the same skill does less to an armoured body than to an unarmoured one of equal health, and more than with a plain blow
(TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE).

Nothing forces a blow: each attacker's own decision picks the attack and the skill."""
import dataclasses

import pytest

from src.config.profiles import PROD_SMALL
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import judge_power
from src.platform.rng import DeterministicRNG
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor

SEED = 42
ATTACKER, TARGET = 1, 2
# The human has 200 health so that it ranks its goblin target below itself (power 34 is the third band); damage reads attack and defence only.
# The targets have 160 health: no blow is over a quarter of it, so nobody is wounded and no stat is recomputed mid-scene. Each target still ranks below its attacker.
# attacker: (kind, faction, archetype, hp, atk, def); target: (kind, faction, archetype, hp, atk)
ATTACKERS = {"orc brute": ("orc", "orc_clan", "orc_brute", 150, 18, 5), "human": ("human", "town_council", "adventurer_hero", 200, 12, 4)}
TARGETS = {"orc brute": ("human", "town_council", "village_worker", 160, 10), "human": ("goblin", "goblin_warband", "goblin_raider", 160, 10)}


def _body(i, x, kind, faction, archetype, hp, atk, def_stat):
    return make_entity(i, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _world(name, armour, skills):
    attacker = _body(ATTACKER, 0, *ATTACKERS[name])
    attacker = dataclasses.replace(attacker, identity=dataclasses.replace(attacker.identity, learned_skills=frozenset(skills)))
    return make_state(entities=[attacker, _body(TARGET, 1, *TARGETS[name], armour)], tick=1, seed=SEED, world_time=1200)


def _blows(name, armour, skills, ticks: int = 40):
    """The attacker's landed blows on the target: (damage, whether it was struck with Power Strike), and the target's hp at the end."""
    state = _world(name, armour, skills)
    assert judge_power(state.entities[ATTACKER], state.entities[TARGET], state).can_overcome, "the attacker must judge it can beat the target, or it never starts the fight"
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    blows, defences, seen, ready = [], [], None, 0
    try:
        for _ in range(ticks):
            kernel.tick_once()
            attacker, target = kernel._state.entities[ATTACKER], kernel._state.entities[TARGET]
            next_ready = attacker.identity.cooldowns.get("power_strike", 0)
            struck_with_skill, ready = next_ready > ready, next_ready
            if target.combat.last_hit_tick != seen and ATTACKER in target.combat.last_hit_attackers:
                seen = target.combat.last_hit_tick
                blows.append((target.combat.last_hit_damage, struck_with_skill))
                defences.append(target.combat.def_stat)
        hp = target.combat.hp
    finally:
        kernel.shutdown()
    print(f"BLOWS attacker={name!r} armour={armour} skills={sorted(skills)} blows={blows} target_defence={defences} target_hp={hp}")
    return blows, hp


def _damages(blows, with_skill):
    return {damage for damage, skill in blows if skill is with_skill}


@pytest.mark.parametrize("name, unarmoured, armoured", [("orc brute", 26, 20), ("human", 17, 12)])
def test_the_same_skill_does_less_to_the_armoured_body_and_more_than_a_plain_blow(name, unarmoured, armoured):
    skill_bare, _ = _blows(name, 0, {"power_strike"})
    skill_armour, _ = _blows(name, 4, {"power_strike"})
    plain_bare, _ = _blows(name, 0, set())  # control: the same scene with no skill learned
    plain_armour, _ = _blows(name, 4, set())

    assert (_damages(skill_bare, True), _damages(skill_armour, True)) == ({unarmoured}, {armoured})  # every skill blow, not only the first
    assert plain_bare and plain_armour and not any(skill for _d, skill in plain_bare + plain_armour)
    assert len(_damages(plain_bare, False)) == len(_damages(plain_armour, False)) == 1
    assert armoured > plain_armour[0][0] and unarmoured > plain_bare[0][0]


@pytest.mark.parametrize("name", sorted(ATTACKERS))
def test_an_attacker_that_knows_only_a_passive_makes_plain_attacks(name):
    assert _blows(name, 4, {"swift_reflexes"}) == _blows(name, 4, set())

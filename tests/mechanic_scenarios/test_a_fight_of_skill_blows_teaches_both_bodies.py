"""Through the real kernel: a fight that a skill blow decides is remembered as fought by the body that struck and by the body it struck, as a plain blow's fight is
(TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT). Two kinds of body strike (#1093 8030177117).

Nothing forces a blow: each attacker's own decision picks the attack and the skill. The target's health is low enough for the first blow to end the fight."""
import dataclasses

import pytest

from src.config.profiles import PROD_SMALL
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor

SEED = 42
ATTACKER, TARGET = 1, 2
# (kind, faction, archetype, hp, atk, def)
FIGHTS = {
    "orc brute": (("orc", "orc_clan", "orc_brute", 150, 18, 5), ("human", "town_council", "village_worker", 8, 10, 0)),
    "human": (("human", "town_council", "adventurer_hero", 120, 12, 4), ("goblin", "goblin_warband", "goblin_raider", 8, 10, 0)),
}


def _body(i, x, kind, faction, archetype, hp, atk, def_stat):
    return make_entity(i, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _learned_after_the_fight(name, skills, ticks: int = 20):
    """What each of the two bodies recorded about the other, and whether Power Strike was used."""
    attacker, target = FIGHTS[name]
    striker = _body(ATTACKER, 0, *attacker)
    striker = dataclasses.replace(striker, identity=dataclasses.replace(striker.identity, learned_skills=frozenset(skills)))
    state = make_state(entities=[striker, _body(TARGET, 1, *target)], tick=1, seed=SEED, world_time=1200)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    try:
        for _ in range(ticks):
            kernel.tick_once()
            if not kernel._state.entities[TARGET].combat.alive:
                break
        final = kernel._state.entities
    finally:
        kernel.shutdown()
    assert not final[TARGET].combat.alive, "the fight must end for there to be an outcome"

    def outcomes(of, about):
        model = final[of].cognition.memory.combat.opponent_stats.get(opponent_subject_key(about))
        return model.outcomes if model else ()

    used_skill = "power_strike" in final[ATTACKER].identity.cooldowns
    learned = (outcomes(ATTACKER, TARGET), outcomes(TARGET, ATTACKER))
    print(f"LEARNED attacker={name!r} skills={sorted(skills)} used_skill={used_skill} attacker_learned={learned[0]} target_learned={learned[1]}")
    return used_skill, learned


@pytest.mark.parametrize("name", sorted(FIGHTS))
def test_a_skill_kill_is_fought_for_both_bodies_as_a_plain_kill_is(name):
    with_skill = _learned_after_the_fight(name, {"power_strike"})
    plain = _learned_after_the_fight(name, set())  # control: what a plain blow teaches

    assert with_skill == (True, (("WON_EASY",), ("LOST",)))
    assert plain == (False, with_skill[1])

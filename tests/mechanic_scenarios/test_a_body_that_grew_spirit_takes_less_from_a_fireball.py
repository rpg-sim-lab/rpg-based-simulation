"""Through the real kernel, default flags: a dwarf and a human kill, reach level 6 and place their points, spirit among them; the spirit a body grew then
makes one fireball take less from it than from its twin that grew none (TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS; Bible ch01, Level Up Rewards).

The twin is the same body with spirit at its start value. Control: the same blow with a weapon takes the same from both."""
import dataclasses

import pytest

from src.core.state import TaskComponent
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios.test_magic_meets_spirit_not_armour_through_the_real_tick import FLAGS, GUARD, MAGE, _seen, _world

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

SEED = 42
TARGET = 2
KINDS = ("dwarf", "human")
BODIES = range(3, 9)
OPEN = ("strength", "vitality", "endurance", "agility", "perception", "spirit")
#: One point short of the XP of the five levels from 1 to 6, so the kill's XP crosses it.
XP = 2818
#: Low enough that a weapon blow takes more than the least 1.
LOW_ARMOUR = 4


def _kill(kind, actor):
    body = make_entity(actor, kind=kind, pos=(0.0, 0.0), hp=100, max_hp=100, atk=50, def_stat=0, readiness=100, attack_range=1, hunger=0.0, sleep_debt=0.0,
                       properties={"faction_id": "town_council", "archetype_id": "frontier_guard"})
    body = dataclasses.replace(body, identity=dataclasses.replace(body.identity, evolution_level=1, evolution_points=XP),
                               task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}))
    other = make_entity(TARGET, kind="human", pos=(1.0, 0.0), hp=1, max_hp=100, atk=1, def_stat=0, readiness=0, hunger=0.0, sleep_debt=0.0,
                        properties={"faction_id": "bandit_company", "archetype_id": "bandit_cutpurse"})
    return make_state(entities=[body, other], tick=20, seed=SEED, world_time=1200)


def _grow(kind, actor):
    """The attributes before and after the levels, through one real tick."""
    run = run_scenario(_kill(kind, actor), ticks=1, observe=lambda s: None, seed=SEED)
    before, after = run.initial_state.entities[actor], run.final_state.entities[actor]
    assert after.identity.evolution_level == 6, f"the staged kill did not reach level 6: {after.identity.evolution_level}"
    return before.attributes, after.attributes


def _first_blow(attributes, *, weapon):
    """What the mage's first blow takes from a body with these attributes: a fireball, or with ``weapon`` the sword of a mage that knows no spell."""
    state = _world("goblin mage", strong=weapon)
    guard = dataclasses.replace(state.entities[GUARD], attributes=attributes)
    mage = state.entities[MAGE]
    if weapon:
        mage = dataclasses.replace(mage, identity=dataclasses.replace(mage.identity, learned_skills=frozenset()))
        guard = dataclasses.replace(guard, combat=dataclasses.replace(guard.combat, def_stat=LOW_ARMOUR, base_def=LOW_ARMOUR))
    state = make_state(entities=[mage, guard], tick=1, seed=SEED, world_time=1200)
    run = run_scenario(state, ticks=900, seed=SEED, flags=FLAGS, trace=_seen, observe=lambda final: final,
                       until=lambda s: MAGE in s.entities[GUARD].combat.last_hit_attackers)
    hit = run.observed.entities[GUARD].combat
    assert MAGE in hit.last_hit_attackers, "the mage never landed a blow"
    cast = run.observed.entities[MAGE].identity.cooldowns.get("fireball", 0) > 0
    assert cast is not weapon, (cast, weapon)
    return hit.last_hit_damage


@pytest.mark.parametrize("kind", KINDS)
def test_the_spirit_a_body_grew_takes_from_a_fireball_and_not_from_a_weapon(kind):
    grown = {actor: _grow(kind, actor) for actor in BODIES}
    placed = {actor: tuple(getattr(after, a) - getattr(before, a) for a in OPEN) for actor, (before, after) in grown.items()}
    assert len(set(placed.values())) > 1, f"every {kind} placed alike: {placed}"
    before, after = max(grown.values(), key=lambda pair: pair[1].spirit - pair[0].spirit)
    assert after.spirit > before.spirit, placed
    twin = dataclasses.replace(after, spirit=before.spirit)

    fire, fire_twin = _first_blow(after, weapon=False), _first_blow(twin, weapon=False)
    steel, steel_twin = _first_blow(after, weapon=True), _first_blow(twin, weapon=True)
    print(f"{kind}: placed {placed}; fireball {fire} against the twin's {fire_twin}; weapon {steel} against {steel_twin}")
    assert fire < fire_twin, (fire, fire_twin)
    assert steel == steel_twin > 1, (steel, steel_twin)

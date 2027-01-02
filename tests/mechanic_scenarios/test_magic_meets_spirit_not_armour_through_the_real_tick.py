"""Through the real kernel, default flags: a mage with a fireball takes down a guard in heavy armour; the fireball starts from intelligence and meets spirit
(TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE).

Two kinds of mage, a human and a goblin. Nothing forces a blow: the mage's own decision picks each one. Controls: the same mage with 50 more strength and a sword does the
same fireball damage, and a guard with 30 spirit needs more casts."""
import dataclasses

import pytest

from src.core.state import EquipSlot, PersonalityComponent
from src.engine.power_judgement import judge_power
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]  # a cast is told by its cooldown rising in the tick of the hit

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
MAGE, GUARD = 1, 2
TICKS = 900
# mage: (kind, faction, archetype); guard: (kind, faction, archetype)
MAGES = {"human mage": ("human", "town_council", "adventurer_hero"), "goblin mage": ("goblin", "goblin_warband", "goblin_raider")}
GUARDS = {"human mage": ("goblin", "goblin_warband", "goblin_raider"), "goblin mage": ("human", "town_council", "village_worker")}
# The strong control is a body with no slash: a strong hero hits harder with its slash than with its fireball, and so would not cast.
STRONG_ARCHETYPES = {"adventurer_hero": "village_worker"}
# The guard's armour is its defence of 60, against which a plain blow does 1. The mage has 600 health so that it ranks the guard below itself; damage reads neither.
ARMOUR = 60
# Attack 12 is strength 5; with 50 more strength (+25) and an iron sword (+10) it is 47.
ATK, STRONG_ATK = 12, 47


def _body(i, x, kind, faction, archetype, *, hp, atk, def_stat, **more):
    return make_entity(i, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1, intelligence=5,
                       personality=PersonalityComponent(bravery=0.5), properties={"faction_id": faction, "archetype_id": archetype}, **more)


def _world(name, *, strong=False, spirit=5):
    kind, faction, archetype = MAGES[name]
    if strong:
        archetype = STRONG_ARCHETYPES.get(archetype, archetype)
    mage = _body(MAGE, 0, kind, faction, archetype, hp=600, atk=STRONG_ATK if strong else ATK, def_stat=4, strength=55 if strong else 5)
    mage = dataclasses.replace(mage, identity=dataclasses.replace(mage.identity, learned_skills=frozenset({"fireball"})),
                               stamina=dataclasses.replace(mage.stamina, current=500.0, max_stamina=500.0))
    if strong:
        mage = dataclasses.replace(mage, equipment=dataclasses.replace(mage.equipment, slots={EquipSlot.MAIN_HAND: "iron_sword"}))
    guard = _body(GUARD, 1, *GUARDS[name], hp=100, atk=10, def_stat=ARMOUR, spirit=spirit)
    state = make_state(entities=[mage, guard], tick=1, seed=SEED, world_time=1200)
    assert judge_power(state.entities[MAGE], state.entities[GUARD], state).can_overcome, "the mage must judge it can beat the guard, or it never starts the fight"
    return state


def _seen(state):
    mage, guard = state.entities[MAGE], state.entities[GUARD].combat
    return mage.identity.cooldowns.get("fireball", 0), guard.last_hit_tick, guard.last_hit_attackers, guard.last_hit_damage


def _fight(name, **kwargs):
    """The fight until the guard is down: the damage of each fireball, the damage of each other blow, and the final state."""
    run = run_scenario(_world(name, **kwargs), ticks=TICKS, seed=SEED, flags=FLAGS, trace=_seen, observe=lambda final: final,
                       until=lambda state: not state.entities[GUARD].combat.alive)
    casts, others, seen, ready = [], [], None, 0
    for next_ready, hit_tick, attackers, damage in run.trace:
        cast, ready = next_ready > ready, next_ready
        if hit_tick != seen and MAGE in attackers:
            seen = hit_tick
            (casts if cast else others).append(damage)
    final = run.observed
    print(f"FIGHT mage={name!r} {kwargs} ticks={run.ticks} casts={casts} other_blows={others} guard_alive={final.entities[GUARD].combat.alive} "
          f"guard_hp={final.entities[GUARD].combat.hp} mage_alive={final.entities[MAGE].combat.alive}")
    return casts, others, final


@pytest.mark.parametrize("name", sorted(MAGES))
def test_a_fireball_takes_down_an_armoured_guard_and_only_spirit_resists_it(name):
    casts, others, final = _fight(name)
    assert not final.entities[GUARD].combat.alive and final.entities[MAGE].combat.alive, "the guard goes down, the mage stands"
    assert set(casts) == {15} and len(casts) >= 3, casts  # 21 against 3.5: the armour does not count
    assert set(others) <= {1}, others  # a plain blow against the same armour

    strong_casts, _others, strong_final = _fight(name, strong=True)  # control: strength and a sword change no fireball
    assert not strong_final.entities[GUARD].combat.alive
    assert set(strong_casts) == {15}, strong_casts

    spirited_casts, _others, spirited_final = _fight(name, spirit=30)  # control: spirit resists it
    assert not spirited_final.entities[GUARD].combat.alive
    assert set(spirited_casts) == {10}, spirited_casts  # 21 against 11
    assert len(spirited_casts) > len(casts), (casts, spirited_casts)

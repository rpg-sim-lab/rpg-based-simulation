"""Through the real kernel, default flags: one point of strength is half a point of attack, and it saves a blow (TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS).

A human and an orc, each with attack 12 at strength 5. The struck body has 39 health, defence 4 and walls on its three free sides, so it cannot walk away.
Attack 12 does 6.86, cut to 6: seven blows. Strength 6 gives attack 12.5, which does 7.27, cut to 7: six blows. An attack cut to a whole number is 12 again and takes
seven. Control: the same body at strength 5."""
import pytest

from src.content.attribute_uses import attribute_uses
from src.core.builder import V2EntityBuilder
from src.core.state import PersonalityComponent
from src.core.updates import AttributeUpdate, EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.power_judgement import judge_power
from tests.helpers.entities import make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, TARGET = 1, 2
TICKS = 300
# attacker: (kind, faction, archetype); target: (kind, faction, archetype)
ATTACKERS = {"orc brute": ("orc", "orc_clan", "orc_brute"), "human": ("human", "town_council", "adventurer_hero")}
TARGETS = {"orc brute": ("human", "town_council", "village_worker"), "human": ("goblin", "goblin_warband", "goblin_raider")}
WALLS = {(2, 0): "WALL", (1, -1): "WALL", (1, 1): "WALL"}  # the target stands at (1, 0), its attacker at (0, 0)


def _body(eid, x, who, *, hp, atk, def_stat):
    kind, faction, archetype = who
    return (V2EntityBuilder(eid).kind(kind).location(float(x), 0.0)
            .identity(personality=PersonalityComponent(bravery=0.5), properties={"faction_id": faction, "archetype_id": archetype})
            .attributes(strength=5)
            .combat(hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, attack_range=1, readiness=100.0)
            .spawn_combat_stats_are_final(attribute_uses())
            .build())


def _world(name, extra_strength):
    """The fight, with the attacker's strength raised by ``extra_strength`` through the apply path, which derives its attack again."""
    attacker = _body(ATTACKER, 0, ATTACKERS[name], hp=600, atk=12, def_stat=4)
    target = _body(TARGET, 1, TARGETS[name], hp=39, atk=1, def_stat=4)
    state = make_state(entities=[attacker, target], tick=1, seed=SEED, world_time=1200, terrain=WALLS)
    update = EntityUpdate(entity_id=ATTACKER, attributes=AttributeUpdate(strength_delta=extra_strength))
    state = ApplyPath.apply_partial(state, StateUpdate(entity_updates={ATTACKER: update}))
    assert judge_power(state.entities[ATTACKER], state.entities[TARGET], state).can_overcome, "the attacker must judge it can beat the target, or it never starts the fight"
    return state


def _seen(state):
    """The tick of the target's last hit by the attacker (None before the first), and the attacker's attack."""
    hit = state.entities[TARGET].combat
    return (hit.last_hit_tick if ATTACKER in hit.last_hit_attackers else None), state.entities[ATTACKER].combat.atk


def _fight(name, extra_strength):
    """The attack the blows were struck with, the number of blows, and whether the target is down."""
    world = _world(name, extra_strength)
    attack = world.entities[ATTACKER].combat.atk
    run = run_scenario(world, ticks=TICKS, seed=SEED, flags=FLAGS, trace=_seen, until=lambda state: not state.entities[TARGET].combat.alive,
                       observe=lambda final: not final.entities[TARGET].combat.alive)
    blows = sorted({tick for tick, _atk in run.trace if tick is not None})
    assert {atk for _tick, atk in run.trace[:-1]} <= {attack}, "the attack must not change while the fight goes on"
    print(f"FIGHT attacker={name!r} attack={attack} blows_at={blows} down={run.observed}")
    return attack, len(blows), run.observed


@pytest.mark.parametrize("name", sorted(ATTACKERS))
def test_half_a_point_of_attack_brings_the_target_down_one_blow_sooner(name):
    assert _fight(name, 1) == (12.5, 6, True)
    assert _fight(name, 0) == (12.0, 7, True)  # control: strength 5

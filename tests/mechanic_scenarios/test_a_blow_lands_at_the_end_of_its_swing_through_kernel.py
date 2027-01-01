"""Through the real kernel, default flags: a body stands still for its swing, and the blow lands half an interval after it starts (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING).

An orc beside a human worker, and a human beside a goblin. Between two ticks of the swing the target is put eight tiles away: it is hit all the same. Control: a target that
stays is hit in the same tick."""
from dataclasses import replace

import pytest

from src.content.actions import swing_length
from src.engine.blow_time import bar_rate, ticks_between_blows
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import scenario_kernel
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, TARGET = 1, 2
# attacker: (kind, faction, archetype, hp, atk); target: (kind, faction, archetype, hp, atk)
PAIRS = {"orc brute": (("orc", "orc_clan", "orc_brute", 500, 18), ("human", "town_council", "village_worker", 160, 1)),
         "human": (("human", "town_council", "adventurer_hero", 500, 12), ("goblin", "goblin_warband", "goblin_raider", 160, 1))}


def _body(eid, x, kind, faction, archetype, hp, atk):
    return make_entity(eid, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=4, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _fight(name, walks_away):
    """The swing's record, the striker's tiles while it lasted, and the tick of the target's first hit."""
    attacker, target = PAIRS[name]
    state = make_state(entities=[_body(ATTACKER, 0, *attacker), _body(TARGET, 1, *target)], tick=1, seed=SEED, world_time=1200)
    kernel = scenario_kernel(state, seed=SEED, flags=FLAGS)
    try:
        for _ in range(60):
            kernel.tick_once()
            record = kernel.state.entities[ATTACKER].action
            if record is not None:
                break
        assert record is not None, "the attacker never started a swing"
        assert ATTACKER not in kernel.state.entities[TARGET].combat.last_hit_attackers, "nothing lands at the start"
        striker = kernel.state.entities[ATTACKER]
        length = swing_length("blow", int(ticks_between_blows(bar_rate(striker))))
        if walks_away:
            gone = kernel.state.entities[TARGET]
            gone = replace(gone, navigation=replace(gone.navigation, position=(9.0, 0.0)))
            kernel._state = replace(kernel.state, entities={**kernel.state.entities, TARGET: gone})
        tiles = [striker.navigation.position]
        while kernel.state.tick <= record.until_tick:
            kernel.tick_once()
            tiles.append(kernel.state.entities[ATTACKER].navigation.position)
        hit = kernel.state.entities[TARGET].combat
        assert ATTACKER in hit.last_hit_attackers
        assert record.until_tick - record.since_tick + 1 == length
        return record, set(tiles), hit.last_hit_tick
    finally:
        kernel.shutdown()


def _blows_of_a_standing_fight(ticks=200):
    """The ticks on which either of two bodies that stand and fight was hit."""
    pair = [make_entity(eid, kind=kind, pos=(float(eid - 1), 0.0), hp=100000, max_hp=100000, atk=12, def_stat=4, readiness=100, attack_range=1,
                        properties={"faction_id": faction, "archetype_id": archetype})
            for eid, (kind, faction, archetype) in ((ATTACKER, ("human", "town_council", "adventurer_hero")), (TARGET, ("goblin", "goblin_warband", "goblin_raider")))]
    kernel = scenario_kernel(make_state(entities=pair, tick=1, seed=SEED, world_time=1200), seed=SEED, flags=FLAGS)
    try:
        hits = set()
        for _ in range(ticks):
            kernel.tick_once()
            hits |= {(eid, body.combat.last_hit_tick) for eid, body in kernel.state.entities.items() if body.combat.last_hit_tick is not None}
        return len(hits)
    finally:
        kernel.shutdown()


def test_two_bodies_that_stand_and_fight_strike_as_often_as_with_a_swing_of_one_tick():
    with one_tick_swings():  # the control: the rate before the swing took time
        instant = _blows_of_a_standing_fight()
    swung = _blows_of_a_standing_fight()
    assert instant > 10 and abs(swung - instant) <= 1, (swung, instant)


@pytest.mark.parametrize("name", sorted(PAIRS))
def test_the_blow_lands_at_the_end_of_the_swing_also_on_a_target_that_walked_away(name):
    for walks_away in (True, False):  # False is the control
        record, tiles, hit_tick = _fight(name, walks_away)
        assert (hit_tick, len(tiles)) == (record.until_tick, 1)

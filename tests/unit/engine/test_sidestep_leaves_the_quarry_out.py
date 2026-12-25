"""The sidestep of a closing move does not count its quarry as a hostile to step away from (COMB-012, TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY).

``_find_sidestep`` alone, on a hand-made world: the chaser stands at (20, 1) and its step to (20, 0) was rejected, so the two sidesteps are (19, 1) and (21, 1). The quarry at (19, 0) touches (19, 1) only,
which is also the nearer of the two to it (1 against 3). The sort is hostiles beside the tile first, distance second.

A quarry that stands on the rejected step itself is counted like any hostile.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import EntityState
from src.engine.closing_step import Quarry
from src.engine.legality import LegalityServiceV2
from src.engine.movement import MovementSystem, SlidingTick, StepQuery, _step_query
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state

CHASER, QUARRY, SECOND_HOSTILE = 1, 3, 4
CHASER_AT, REJECTED_STEP, QUARRY_AT, SECOND_AT = (20.0, 1.0), (20.0, 0.0), (19.0, 0.0), (19.0, 2.0)
BESIDE_QUARRY, AWAY = (19.0, 1.0), (21.0, 1.0)


def _body(body_id, pos, kind, faction, archetype, hunger=0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=pos, hp=300, max_hp=300, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


KINDS = {
    "a_guard_after_an_orc": (("human", "town_council", "frontier_guard", 0.0), ("orc", "orc_clan", "orc_brute", 0.0)),
    "a_wolf_after_a_person": (("wolf", "wild_beast_pack", "hungry_wolf", 85.0), ("human", "town_council", "village_worker", 0.0)),
}


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(("second_hostile", "quarry_id", "expected"), [
    (True, QUARRY, AWAY),  # one hostile still counts at (19, 1), none at (21, 1)
    (False, QUARRY, BESIDE_QUARRY),  # neither tile counts a hostile, so the nearer one
    (False, None, AWAY),  # not a closing move: the quarry counts like any hostile
], ids=["second_hostile_is_stepped_round", "quarry_alone_is_stepped_beside", "no_quarry_counts_every_hostile"])
def test_the_sidestep_counts_every_hostile_but_the_quarry(kind, second_hostile, quarry_id, expected):
    chaser_spec, quarry_spec = KINDS[kind]
    chaser = _body(CHASER, CHASER_AT, *chaser_spec)
    bodies = [chaser, _body(QUARRY, QUARRY_AT, *quarry_spec)]
    if second_hostile:
        bodies.append(_body(SECOND_HOSTILE, SECOND_AT, *quarry_spec))
    state = make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME)

    beside = [QUARRY, SECOND_HOSTILE] if second_hostile else [QUARRY]
    assert LegalityServiceV2.get_engaged_hostiles_at_pos(BESIDE_QUARRY, chaser, state) == beside
    assert LegalityServiceV2.get_engaged_hostiles_at_pos(AWAY, chaser, state) == []

    query = StepQuery(REJECTED_STEP, QUARRY_AT, 1.0, quarry_id)

    assert MovementSystem._find_sidestep(chaser, query, state) == expected


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(("quarry_now", "expected"), [
    (REJECTED_STEP, AWAY),  # the quarry itself took the tile: it still counts at (19, 1), beside the tile it stood on at tick start
    (QUARRY_AT, BESIDE_QUARRY),  # control: it stayed, so it is left out
], ids=["the_quarry_took_the_step", "the_quarry_stayed"])
def test_the_quarry_is_left_out_only_when_it_is_not_on_the_rejected_step(kind, quarry_now, expected):
    chaser_spec, quarry_spec = KINDS[kind]
    chaser = _body(CHASER, CHASER_AT, *chaser_spec)
    state = make_state(entities=[chaser, _body(QUARRY, QUARRY_AT, *quarry_spec)], tick=1, seed=42, world_time=DAY_WORLD_TIME)
    quarry = Quarry((int(quarry_now[0]), int(quarry_now[1])), quarry_now != QUARRY_AT, body_id=QUARRY)

    query = _step_query(REJECTED_STEP, QUARRY_AT, 1.0, SlidingTick(quarry=quarry))

    assert MovementSystem._find_sidestep(chaser, query, state) == expected

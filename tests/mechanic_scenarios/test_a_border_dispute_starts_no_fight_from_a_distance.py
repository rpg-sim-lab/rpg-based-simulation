"""A contextual enemy is one in a fight, or within 5 tiles: seen from farther away, nobody chooses to go and fight it (ch04, COMBAT_ENGAGE; COMB-367's rule for goals).

Real kernel ticks, default flags, a townsperson and a lizardfolk alone on open ground by day. The bodies think within the first ticks.
MAIN      7 and 10 tiles apart, no blow yet: neither chooses the fight. Before the change both did, and stood still holding it.
CONTROL 1 the same pair just after the lizardfolk hit the townsperson: the townsperson chooses it while still more than 5 tiles away, so the blow decides and not the distance.
CONTROL 2 an orc and a goblin, whose rows are plainly hostile, 7 tiles apart and no blow: both choose it, so distance alone does not stop a real enmity.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

START = 117  # just before the bodies' goal pass
TICKS = 25   # more than one goal pass (every 20 ticks)
CONTEXTUAL_TILES = 5
OTHER, SUBJECT = 1, 2  # the subject's goal pass comes first, before the other has closed the distance
TOWNSPERSON, LIZARDFOLK = ("human", "town_council"), ("lizardfolk", "swamp_tribe")
ORC, GOBLIN = ("orc", "orc_clan"), ("goblin", "goblin_warband")


def _body(eid, who, x, bravery):
    species, faction_id = who
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    body = (V2EntityBuilder(eid).kind(species).location(x, 20.0).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .lifecycle(active=True).inventory(gold=0).combat(hp=100, max_hp=100, atk=10, attack_range=1, alive=True, readiness=100.0).build())
    return replace(body, identity=replace(body.identity, personality=replace(body.identity.personality, bravery=bravery)))


def _choices(subject, other, tiles, *, hit=False, bravery=0.0):
    """Who chose the fight goal, and how far apart the two were at the tick it first held it."""
    me, them = _body(SUBJECT, subject, 20.0, bravery), _body(OTHER, other, 20.0 + tiles, bravery)
    if hit:
        me = replace(me, combat=replace(me.combat, hp=92, last_attacker_id=OTHER, last_hit_tick=START - 1, last_hit_damage=8, last_hit_attackers=(OTHER,), last_hit_damages=(8,)))
    state = AuthoritativeState(tick=START, seed=42, entities={OTHER: them, SUBJECT: me}, world_time=DAY_WORLD_TIME,
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    chosen = {}
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            bodies = kernel._state.entities
            (ax, ay), (bx, by) = bodies[OTHER].navigation.position, bodies[SUBJECT].navigation.position
            for body in bodies.values():
                if any(project.kind == "combat_engage" for project in body.strategic.projects.values()):
                    chosen.setdefault(body.id, abs(ax - bx) + abs(ay - by))
    finally:
        kernel.shutdown()
    return chosen


@pytest.mark.parametrize("tiles", [7, 10])
def test_nobody_chooses_the_fight_before_a_blow(tiles):
    assert _choices(TOWNSPERSON, LIZARDFOLK, tiles) == {}


@pytest.mark.parametrize("tiles", [7, 10])
def test_control_the_one_who_was_hit_chooses_it_from_the_same_distance(tiles):
    chosen = _choices(TOWNSPERSON, LIZARDFOLK, tiles, hit=True)
    assert chosen.get(SUBJECT, 0) > CONTEXTUAL_TILES, f"the blow, not the distance, must decide: {chosen}"


def test_control_two_plainly_hostile_peoples_choose_it_at_seven_tiles_before_any_blow():
    chosen = _choices(ORC, GOBLIN, 7, bravery=0.7)  # equals: the most timid (0, the builder default) would turn back once the other closes
    assert set(chosen) == {OTHER, SUBJECT} and chosen[SUBJECT] > CONTEXTUAL_TILES, chosen

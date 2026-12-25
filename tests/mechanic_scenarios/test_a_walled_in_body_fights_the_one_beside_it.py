"""A flight a body cannot take a first step on is no way out: enclosed, it turns on the enemy beside it
(TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA).

Real kernel ticks. A badly hurt body has just been hit by a townsperson beside it.
MAIN     terrain walls stand on its other three sides: it strikes and does not move.
CONTROL  the tile away from the enemy is free: it leaves by it.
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

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

START = 117
TICKS = 25
ENEMY, SUBJECT = 1, 2
AT = (20.0, 20.0)
WEST, NORTH, SOUTH = (19.0, 20.0), (20.0, 19.0), (20.0, 21.0)
ORC, GOBLIN = ("orc", "orc_clan"), ("goblin", "goblin_warband")


def _body(eid, who, pos, *, hp=100, atk=10, readiness=100.0):
    species, faction_id = who
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    body = (V2EntityBuilder(eid).kind(species).location(*pos).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .lifecycle(active=True).inventory(gold=0).combat(hp=hp, max_hp=100, atk=atk, def_stat=0, attack_range=1, alive=True, readiness=readiness).build())
    return replace(body, combat=replace(body.combat, readiness_speed=10.0 if readiness else 0.0))


def _run(people, walls):
    """The tiles the subject stood on, and the least hp the enemy had. ``walls`` are WALL terrain tiles."""
    me = _body(SUBJECT, people, AT, hp=30)
    me = replace(me, combat=replace(me.combat, last_attacker_id=ENEMY, last_hit_tick=START - 1, last_hit_damage=5, last_hit_attackers=(ENEMY,),
                                    last_hit_damages=(5,)))
    bodies = [me, _body(ENEMY, ("human", "town_council"), (21.0, 20.0), atk=12, readiness=0.0)]  # it stays where it stands
    state = AuthoritativeState(tick=START, seed=42, entities={b.id: b for b in bodies}, world_time=DAY_WORLD_TIME,
                               terrain={(int(x), int(y)): "WALL" for x, y in walls},
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    stood, enemy_hp = [], 100
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            now = kernel._state.entities
            stood.append(tuple(now[SUBJECT].navigation.position))
            enemy_hp = min(enemy_hp, now[ENEMY].combat.hp)
    finally:
        kernel.shutdown()
    return stood, enemy_hp


@pytest.mark.parametrize("people", [ORC, GOBLIN], ids=["orc", "goblin"])
def test_enclosed_it_strikes_the_enemy_beside_it(people):
    stood, enemy_hp = _run(people, (WEST, NORTH, SOUTH))
    assert set(stood) == {AT}, stood
    assert enemy_hp < 100, "it never struck"


@pytest.mark.parametrize("people", [ORC, GOBLIN], ids=["orc", "goblin"])
def test_control_with_one_free_tile_away_from_the_enemy_it_flees(people):
    stood, _ = _run(people, (NORTH, SOUTH))
    assert any(x < AT[0] for x, _ in stood), stood

"""Real-kernel scene: a hurt body on a town tile gains exactly the hit points its twin outside gains over the same ticks (divergence 2.360).

The twins differ only in whether the tile under them is a town tile. Natural healing is all either gets: slow, twice as fast at rest (ch01)."""
from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import replace

import pytest

from src.content.body_states import with_body_states
from src.core.enums import Faction
from src.core.lodging_rules import is_resting_awake
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine.cadence import SystemCadence
from src.engine.kernel import Kernel
from src.engine.sleep_debt import is_asleep
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.unit.engine.lodging_kernel import hero, profile, run

SPOT = (20.0, 20.0)
TICKS = 200
# Above the recover goal's start line a rested body stays awake; well under it, a body with no coin rests on its own tile.
AWAKE_SHARE, RESTING_SHARE = 0.75, 0.40


@pytest.fixture(autouse=True)
def _quiet_logs() -> Iterator[None]:
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _hurt(kind: str, faction: Faction, share: float) -> EntityState:
    body = hero(1, SPOT, debt=0.0, gold=0, action=None, project=False)
    identity = replace(body.identity, faction=faction, properties={"species_id": kind})
    combat = replace(body.combat, hp=round(body.combat.max_hp * share))
    stamina = replace(body.stamina, current=body.stamina.max_stamina)
    return with_body_states(replace(body, kind=kind, identity=identity, combat=combat, stamina=stamina))


def _gain(body: EntityState, town_cadence: int, on_town_ground: bool) -> tuple[int, list[bool]]:
    """Hit points gained over ``TICKS`` ticks of a real kernel, and per tick whether the body was resting or asleep."""
    tile = (int(SPOT[0]), int(SPOT[1]))
    region = RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)
    state = AuthoritativeState(tick=1, seed=1, entities={1: body}, regions={"r1": region}, town_center=(0.0, 0.0), next_entity_id=2, next_node_id=1000,
                               terrain={(x, y): "plain" for x in range(30) for y in range(30)},
                               town_tiles={tile} if on_town_ground else set(), town_entity_ids={1} if on_town_ground else set())
    k = Kernel(profile().model_copy(update={"cadence": SystemCadence(town_resolution=town_cadence)}), state, DeterministicRNG(1), governor=PinnedNormalGovernor(),
               flags={"no_frame_pacing": True})
    try:
        resting = []
        for _ in range(TICKS):
            run(k, 1)
            now = k._state.entities[1]
            assert now.navigation.position == SPOT, "the body stays on the tile it was placed on"
            resting.append(is_resting_awake(now.task) or is_asleep(now))
        return k._state.entities[1].combat.hp - body.combat.hp, resting
    finally:
        k.shutdown()


@pytest.mark.parametrize("town_cadence", [1, 10])
@pytest.mark.parametrize("share", [AWAKE_SHARE, RESTING_SHARE], ids=["awake", "resting"])
@pytest.mark.parametrize("faction", [Faction.HERO_GUILD, Faction.MONSTER_HORDE], ids=["friend_of_the_town", "enemy_of_the_town"])
@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_hurt_body_gains_on_a_town_tile_what_it_gains_outside(kind: str, faction: Faction, share: float, town_cadence: int) -> None:
    """The twin on the town tile and the twin outside rest on the same ticks and gain the same."""
    body = _hurt(kind, faction, share)
    gained_in_town, rest_in_town = _gain(body, town_cadence, on_town_ground=True)
    gained_outside, rest_outside = _gain(body, town_cadence, on_town_ground=False)

    assert rest_in_town == rest_outside
    assert (sum(rest_outside) > TICKS // 2) is (share == RESTING_SHARE), "the row is what it says: awake, or resting"
    assert 0 < gained_outside < 10, "natural healing, and no more"
    assert gained_in_town == gained_outside

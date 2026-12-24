"""The 3 gate worlds at s42 compile to the pinned role and faction per body (G5 "at t0"). frontier_living_world is as before item 8 stage 8a0;
urban_political and crowded_frontier differ from it only in their three heroes, which stage 8d made people of the town council.

The pinned counts are ``(role, faction) -> bodies`` read from BASE (origin/rpg-ubuntu-item8-kernel-spec 14bb3afd6),
except the heroes' (0, 2); a content change that moves them re-pins them here on purpose."""
import collections
from pathlib import Path

import pytest

from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

SEED = 42
_WORLDS = str(Path(__file__).resolve().parents[3] / "data" / "worlds")
# (0, 2): the three heroes are of the town council since M1 item 8 stage 8d (hero_adventurers.yaml); they were (0, 0), of the hero guild.
EXPECTED = {
    "urban_political": {(0, 2): 3, (1, 3): 9, (4, 2): 9, (5, 1): 4, (5, 2): 5},
    "frontier_living_world": {(1, 3): 6, (2, 1): 21, (2, 3): 6, (4, 2): 9, (5, 1): 8, (5, 2): 5},
    "crowded_frontier": {(0, 2): 3, (1, 3): 3, (2, 1): 10, (4, 2): 9, (5, 1): 8, (5, 2): 5},
}


@pytest.mark.parametrize("world", sorted(EXPECTED))
def test_gate_worlds_t0_identity_unchanged(world):
    spec, context = WorldRepository(_WORLDS).load_world_with_context(world)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    counts = collections.Counter((int(e.identity.role), int(e.identity.faction)) for e in state.entities.values())
    assert dict(counts) == EXPECTED[world]

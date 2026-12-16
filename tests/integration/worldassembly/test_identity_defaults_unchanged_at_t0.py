"""The 3 gate worlds at s42 compile to the same role and faction per body as before item 8 stage 8a0 (G5 "at t0").

The pinned counts are ``(role, faction) -> bodies`` read from BASE (origin/rpg-ubuntu-item8-kernel-spec 14bb3afd6); a content change that moves them re-pins them here on purpose."""
import collections
from pathlib import Path

import pytest

from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

SEED = 42
_WORLDS = str(Path(__file__).resolve().parents[3] / "data" / "worlds")
EXPECTED = {
    "urban_political": {(0, 0): 3, (1, 3): 9, (4, 2): 9, (5, 1): 4, (5, 2): 5},
    "frontier_living_world": {(1, 3): 6, (2, 1): 21, (2, 3): 6, (4, 2): 9, (5, 1): 8, (5, 2): 5},
    "crowded_frontier": {(0, 0): 3, (1, 3): 3, (2, 1): 10, (4, 2): 9, (5, 1): 8, (5, 2): 5},
}


@pytest.mark.parametrize("world", sorted(EXPECTED))
def test_gate_worlds_t0_identity_unchanged(world):
    spec, context = WorldRepository(_WORLDS).load_world_with_context(world)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    counts = collections.Counter((int(e.identity.role), int(e.identity.faction)) for e in state.entities.values())
    assert dict(counts) == EXPECTED[world]

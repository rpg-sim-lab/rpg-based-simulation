"""highland_traverse's hometown compiles as an owned town, so the world's town centre is derived from it.

The walk scenario that stood here is retired (TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT): it guarded against a walk "to town" aimed at the map's corner, which `town_center`'s old default caused.
A world with no town now has no town centre and sends nobody anywhere.
"""
from __future__ import annotations

import pytest

from src.core.state import AuthoritativeState
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

pytestmark = [pytest.mark.domain("world_dynamics"), pytest.mark.level("mechanic_scenario")]

SEED = 42


def _world() -> AuthoritativeState:
    spec, context = WorldRepository("data/worlds").load_world_with_context("highland_traverse")
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def test_the_compiled_hometown_is_an_owned_town():
    state = _world()
    hometown = state.regions["hometown"]
    assert (hometown.kind, hometown.influence, hometown.owner_faction_id) == ("TOWN", 100.0, 2)
    min_x, min_y, max_x, max_y = hometown.bounds
    assert {(min_x, min_y), ((min_x + max_x) // 2, (min_y + max_y) // 2)} <= set(state.town_tiles)

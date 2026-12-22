"""Every world with the hero_adventurers module compiles to exactly one guild holding exactly one guild hall; every other world has none (G7; item 8 stage 8b; ORG-05)."""
from pathlib import Path

import pytest

from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

SEED = 42
_WORLDS = Path(__file__).resolve().parents[3] / "data" / "worlds"
_MODULE_WORLDS = sorted(p.parent.name for p in _WORLDS.glob("*/world.yaml") if "hero_adventurers" in p.read_text(encoding="utf-8"))


def _compiled(world):
    spec, context = WorldRepository(str(_WORLDS)).load_world_with_context(world)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def test_the_module_worlds_are_the_ten_the_ticket_names():
    assert len(_MODULE_WORLDS) == 10 and {"urban_political", "crowded_frontier"} <= set(_MODULE_WORLDS)
    assert "frontier_living_world" not in _MODULE_WORLDS


@pytest.mark.parametrize("world", _MODULE_WORLDS)
def test_module_worlds_have_exactly_one_guild_hall(world):
    state = _compiled(world)
    halls = [b for b in state.buildings.values() if b.kind == "guild_hall"]
    assert len(halls) == 1, "the module lists one hall"
    assert list(state.guilds) == ["guild_hall"]
    guild = state.guilds["guild_hall"]
    assert guild.building_ids == (halls[0].id,) and guild.founded_tick == 0 and guild.memberships == ()


def test_the_starting_trio_are_not_preseeded_as_members():
    state = _compiled("urban_political")
    assert all(not g.memberships for g in state.guilds.values()), "joining is a choice made in play (owner Q1 = A)"


def test_a_world_without_the_module_has_no_guild_and_no_hall():
    state = _compiled("frontier_living_world")
    assert state.guilds == {} and not any(b.kind == "guild_hall" for b in state.buildings.values())

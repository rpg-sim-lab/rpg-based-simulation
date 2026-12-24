"""
TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY

A body made mid-run draws its personality by (world seed, entity id) and faction, like a compiled or born one. Left at the default, its
bravery is 0.0 and it flees, presses on and picks its action style as the most timid body in the world.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from src.content_semantics.personality import build_personality_for_entity, get_action_style_for_bravery
from src.core.state import AuthoritativeState
from src.domains.campaigns.runner import SimulationAnalysisRunner
from src.domains.campaigns.schema import ActorDistribution, CampaignSpec
from src.systems.world_systems.generator import EntityGenerator

SPAWNS = {
    "hero": (lambda g, s: g.spawn_hero((0.0, 0.0), state=s), "town_council"),
    "monster_with_catalog_faction": (lambda g, s: g.spawn_monster((0.0, 0.0), state=s, species="goblin", occupation="goblin_warrior"), "goblin_warband"),
    "monster_without_one": (lambda g, s: g.spawn_monster((0.0, 0.0), state=s, species="world_boss", occupation="world_boss"), "monster_horde"),
    "magical_demonic": (lambda g, s: g.spawn_magical_demonic_entity((0.0, 0.0), state=s), "monster_horde"),
    "goblin": (lambda g, s: g.spawn_goblin((0.0, 0.0), state=s), "goblin_warband"),
}


@pytest.mark.parametrize("name", sorted(SPAWNS))
def test_a_spawned_body_draws_by_world_seed_id_and_faction(name):
    spawn, faction_id = SPAWNS[name]
    state = AuthoritativeState(tick=700, seed=42)
    body = spawn(EntityGenerator.for_state(state), state)

    expected = build_personality_for_entity(body.id, faction_id, state.seed)
    assert body.identity.personality == expected  # the world seed, not the generator's seed + tick
    assert body.combat.action_style == get_action_style_for_bravery(expected.bravery)


def test_the_catalog_faction_of_the_label_wins_over_the_enum_faction():
    state = AuthoritativeState(tick=700, seed=42)
    body = EntityGenerator.for_state(state).spawn_monster((0.0, 0.0), state=state, species="goblin", occupation="harpy")

    expected = build_personality_for_entity(body.id, "wild_beast_pack", state.seed)
    assert expected != build_personality_for_entity(body.id, "monster_horde", state.seed)  # else this case tells the two apart for nothing
    assert body.identity.personality == expected


def test_the_campaign_runner_heroes_have_a_personality():
    spec = CampaignSpec(campaign_id="c", seed=7, ticks=1, world_pack="w", actors=ActorDistribution(count=3, start_region="town", start_level=1))
    state = SimulationAnalysisRunner()._initial_state(spec, None)
    for i, hero in state.entities.items():
        assert hero.identity.personality == build_personality_for_entity(i, "hero_guild", spec.seed)
        assert hero.combat.action_style == get_action_style_for_bravery(hero.identity.personality.bravery)


# Packages that build fixtures for proofs and benchmarks, not bodies of a running world; and the builder itself.
_NOT_LIVE = ("src/certification/", "src/perf/", "src/testing/", "src/observability/readiness/", "src/entities/checked_builder.py", "src/core/builder.py")
_BUILDERS = {"V2EntityBuilder", "species_builder"}


def _builder_functions_without_personality(source: str) -> list[str]:
    missing = []
    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
        builds = any(getattr(c.func, "id", None) in _BUILDERS for c in calls)
        if builds and not any(k.arg == "personality" for c in calls for k in c.keywords):
            missing.append(fn.name)
    return missing


def test_every_live_builder_sets_a_personality():
    root = Path(__file__).resolve().parents[3]
    live = [p for p in (root / "src").rglob("*.py") if not p.relative_to(root).as_posix().startswith(_NOT_LIVE)]
    missing = {p.relative_to(root).as_posix(): names for p in live if (names := _builder_functions_without_personality(p.read_text()))}
    assert missing == {}


def test_the_guard_catches_a_builder_without_one():
    assert _builder_functions_without_personality("def f(i):\n    return species_builder(i, 'goblin', 'x').build()\n") == ["f"]

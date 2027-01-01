"""Through the real kernel, default flags: a founder of a compiled world carries the traits of its archetype, so its mage learns Fireball at the level that offers
it and its farmer does not (Bible ch01; TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE).

The mage and the farmer are both human founders of one compiled world (medium wits); each reaches level 10 by the same kill. The farmer is the control."""
from __future__ import annotations

import dataclasses
from functools import lru_cache
from typing import Any

import pytest

from src.content.progression_settings import progression_settings
from src.core.enums import EntityRole
from src.core.state import AuthoritativeState, EntityState, TaskComponent
from src.progression.leveling import LevelingService
from src.worldbuilding.repository import WorldRepository
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import DEFAULT_WORLDS_DIR, compile_world, run_scenario

# The one-tick kill is about what a level offers, not about a swing's time.
pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

SEED = 42
WORLD = "generated_frontier_3_42"
FOUNDER, TARGET = 1, 2
FIREBALL_LEVEL = 10


@lru_cache(maxsize=None)
def _compiled() -> AuthoritativeState:
    return compile_world(WORLD, SEED)


def _founder(archetype_id: str) -> EntityState:
    return next(e for _, e in sorted(_compiled().entities.items()) if e.identity.properties.get("archetype_id") == archetype_id)


def _declared_traits(archetype_id: str) -> set:
    _spec, context = WorldRepository(DEFAULT_WORLDS_DIR).load_world_with_context(WORLD)
    return next(set(p.traits) for p in context.entities.values() if p.archetype_id == archetype_id)


def _raised_to_the_fireball_level(archetype_id: str) -> Any:
    """The founder as compiled, after the kill that takes it from one level below to the level that offers Fireball."""
    founder = _founder(archetype_id)
    level = FIREBALL_LEVEL - 1
    body = dataclasses.replace(
        founder, id=FOUNDER,
        navigation=dataclasses.replace(founder.navigation, position=(0.0, 0.0), home_position=None, region_id=None),
        identity=dataclasses.replace(founder.identity, evolution_level=level,
                                     evolution_points=LevelingService.get_xp_required(level, progression_settings()) - 1),
        combat=dataclasses.replace(founder.combat, atk=50, readiness=100),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}))
    target = make_entity(TARGET, kind="goblin", pos=(1.0, 0.0), hp=1, max_hp=1, atk=1, def_stat=0, attack_range=1, role=EntityRole.CITIZEN,
                         properties={"faction_id": "goblin_warband"}, readiness=0)
    final = run_scenario(make_state(entities=[body, target], tick=20, seed=SEED, world_time=1200), ticks=1, seed=SEED,
                         observe=lambda last: last.entities[FOUNDER]).observed
    assert final.identity.evolution_level == FIREBALL_LEVEL, f"the staged kill did not reach the level: {final.identity.evolution_level}"
    return final


def test_a_founder_mage_learns_fireball_and_a_founder_farmer_does_not() -> None:
    """The mage's founder has its archetype's traits and learns Fireball; the farmer's, raised the same way, does not."""
    assert "magic_sensitive" in _declared_traits("apprentice_mage") and "magic_sensitive" not in _declared_traits("village_worker")
    assert set(_founder("apprentice_mage").identity.traits) == _declared_traits("apprentice_mage")

    mage = _raised_to_the_fireball_level("apprentice_mage")
    farmer = _raised_to_the_fireball_level("village_worker")

    print(f"LEARNED mage={sorted(mage.identity.learned_skills)} farmer={sorted(farmer.identity.learned_skills)}")
    assert "swift_reflexes" in mage.identity.learned_skills and "swift_reflexes" in farmer.identity.learned_skills
    assert "fireball" in mage.identity.learned_skills
    assert "fireball" not in farmer.identity.learned_skills

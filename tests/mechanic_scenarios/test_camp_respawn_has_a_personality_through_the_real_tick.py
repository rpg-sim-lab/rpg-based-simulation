"""
TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY

A camp respawn made by the kernel's own tick has the personality seeded for its id: the same world seed gives the same bravery, another
seed another. The camp respawn path needs ENABLE_CREATURE_TERRITORY_LIFECYCLE, which is OFF by default.

The state starts on a world-dynamics cadence tick, so the kernel's first tick runs the respawn while the parent still stands in the camp
(it walks out of the camp's reach long before the next cadence tick).
"""
from __future__ import annotations

from src.content_semantics.personality import build_personality_for_entity
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, CampState, EntityState, IdentityComponent, NavigationComponent, RegionState
from src.engine.kernel import Kernel
from src.config.profiles import PROD_SMALL
from src.platform.rng import DeterministicRNG


def _respawned(seed: int) -> EntityState:
    parent = EntityState(
        id=1,
        kind="goblin",
        identity=IdentityComponent(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, occupation="goblin_warrior", territory_maturity=99.999),
        navigation=NavigationComponent(position=(50.0, 50.0)),
    )
    state = AuthoritativeState(
        tick=PROD_SMALL.cadence.world_dynamics,
        seed=seed,
        regions={"forest": RegionState(id="forest", name="The Deep Woods", kind="forest", bounds=(0, 0, 100, 100))},
        camps={"camp_1": CampState(id="camp_1", kind="goblin", position=(50, 50), maturity=10.0)},
        entities={1: parent},
        feature_flags={"ENABLE_CREATURE_TERRITORY_LIFECYCLE": "ON"},
    )
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(seed), flags={"no_frame_pacing": True, "no_replay": True})
    try:
        kernel.tick_once()
        born = [e for i, e in kernel._state.entities.items() if i != 1]
    finally:
        kernel.shutdown()
    assert born, "no camp respawn on the cadence tick"
    return born[0]


def test_a_camp_respawn_has_the_seeded_personality():
    mob = _respawned(42)
    assert mob.identity.personality == build_personality_for_entity(mob.id, "goblin_warband", 42)
    assert _respawned(42).identity.personality == mob.identity.personality
    assert _respawned(43).identity.personality.bravery != mob.identity.personality.bravery

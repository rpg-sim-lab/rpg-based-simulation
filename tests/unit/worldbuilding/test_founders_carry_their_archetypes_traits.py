"""A founder carries the traits of its population's profile, as a spawned body of that profile does (TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE)."""
from types import SimpleNamespace
from typing import Iterable, Optional, Tuple

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState
from src.worldassembly.context import CompileContext
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldbuilding.founder_content import with_declared_content
from src.worldbuilding.repository import WorldRepository
from tests.helpers.scenario import DEFAULT_WORLDS_DIR, compile_world

pytestmark = [pytest.mark.domain("worldbuilding"), pytest.mark.level("unit")]

WORLD = "generated_frontier_3_42"


def _compiled_and_context() -> Tuple[AuthoritativeState, CompileContext]:
    _spec, context = WorldRepository(DEFAULT_WORLDS_DIR).load_world_with_context(WORLD)
    return compile_world(WORLD, 42), context


def test_every_founder_has_its_profiles_traits() -> None:
    """Each founder whose population names an archetype carries exactly that profile's traits."""
    state, context = _compiled_and_context()
    by_archetype = {p.archetype_id: set(p.traits) for p in context.entities.values() if p.archetype_id}
    checked = 0
    for entity in state.entities.values():
        archetype_id = entity.identity.properties.get("archetype_id")
        if archetype_id in by_archetype:
            assert set(entity.identity.traits) == by_archetype[archetype_id], archetype_id
            checked += 1
    assert checked and "apprentice_mage" in by_archetype and by_archetype["apprentice_mage"]


def test_a_founder_and_a_spawned_body_of_one_archetype_have_the_same_traits() -> None:
    """The two build paths agree on a mage's traits."""
    state, context = _compiled_and_context()
    spawned = WorldEntitySpawner().spawn_from_context(context, warmed_catalog())

    def mage_traits(entities: Iterable[EntityState]) -> set:
        return {frozenset(e.identity.traits) for e in entities if e.identity.properties.get("archetype_id") == "apprentice_mage"}

    founders = mage_traits(state.entities.values())
    assert len(founders) == 1 and "magic_sensitive" in next(iter(founders))
    assert mage_traits(spawned.values()) == founders


@pytest.mark.parametrize("profile",[None, SimpleNamespace(traits=[], starting_gold=0, starting_items={})], ids=["no_profile", "empty_list"])
def test_no_profile_or_an_empty_list_gives_no_trait_and_keeps_what_the_body_had(profile: Optional[SimpleNamespace]) -> None:
    """Without declared traits the builder is left as it was."""
    context = SimpleNamespace(entities={} if profile is None else {"pop": profile})
    plain = V2EntityBuilder(1).kind("human").identity(traits={"own"})
    assert set(with_declared_content(plain, context, None, "pop").build().identity.traits) == {"own"}

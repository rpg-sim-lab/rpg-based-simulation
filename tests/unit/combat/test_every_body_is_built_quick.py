"""A body compiled, spawned, born or rebuilt is as quick, and as hard to hit cleanly, from its first tick as after any later derivation.

The quickness and graze rows are changed to count from nothing, so every body a path builds with any agility must be above the plain values."""
from __future__ import annotations

import pytest

from src.content.blow_settings import graze_chance, readiness_gain
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.state import AuthoritativeState
from src.core.updates import AttributeUpdate, EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.entities.archetype_factory import ArchetypeEntityFactory, NewbornBirth
from src.systems.lifecycle_systems.genetics import GeneticsSystem
from src.systems.world_systems.generator import EntityGenerator
from tests.helpers.changed_blow_data import USES_FILE, warm_changed_content
from tests.helpers.scenario import compile_world
from tests.unit.entities.test_archetype_entity_factory import _contract, _spawn

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]


@pytest.fixture(autouse=True)
def quickness_from_nothing(monkeypatch, tmp_path):
    def edit(record):
        next(row for row in record["uses"] if row["changes"] == "quickness")["counted_from"] = 0
        next(row for row in record["uses"] if row["changes"] == "graze_chance")["counted_from"] = 0

    warm_changed_content(monkeypatch, tmp_path, USES_FILE, edit)


def _assert_quick(bodies) -> None:
    assert bodies
    for body in bodies:
        assert body.attributes.agility > 0, body.id
        assert body.combat.readiness_speed == readiness_gain(body.attributes) > 10.0, (body.id, body.kind)
        chance = graze_chance(body.attributes, body.equipment, body.identity.learned_skills, body.identity.traits)
        assert body.combat.evasion == chance > 0.05, (body.id, body.kind)


def test_compiled_bodies():
    _assert_quick(list(compile_world("frontier_living_world", 42).entities.values()))


def test_bodies_spawned_during_a_run():
    spawner = EntityGenerator(seed=1)

    _assert_quick([spawner.spawn_hero((1.0, 1.0)), spawner.spawn_monster((3.0, 1.0), species="wolf", occupation=None),
                   spawner.spawn_magical_demonic_entity((5.0, 1.0)), spawner.spawn_goblin((7.0, 1.0))])


def test_a_spawned_archetype_and_a_newborn():
    factory, contract = ArchetypeEntityFactory(), _contract()
    body = factory.build_entity(1, contract, _spawn())
    profile = GeneticsSystem.generate_profile_from_seed(1)
    child = factory.build_newborn(2, contract, NewbornBirth(body, body, (3.0, 4.0), 1, 42, profile, profile, "r1", EntityRole.CITIZEN))

    _assert_quick([body, child])


def test_a_rebuilt_body():
    body = V2EntityBuilder(1).kind("goblin").attributes(agility=5).combat(hp=100, max_hp=100, readiness_speed=10.0).build()
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, attributes=AttributeUpdate(agility_delta=10))})

    after = ApplyPath.apply_generation(AuthoritativeState(tick=1, seed=1, entities={1: body}), update, 2, 2).entities[1]

    assert after.attributes.agility == 15
    _assert_quick([after])

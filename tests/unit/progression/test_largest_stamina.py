"""A body's largest stamina is 100 and 5 more per endurance above 5: a new body starts full at it, a recompute keeps current stamina under it,
and a level refills to it (TCK-20261228-RUNNING-COSTS-BREATH)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.attribute_uses import attribute_uses
from src.content.progression_settings import largest_stamina
from src.core.builder import V2EntityBuilder
from src.core.state import StaminaComponent
from src.core.updates import AttributeUpdate, EntityUpdate, IdentityUpdate
from src.engine.apply import ApplyPath
from src.systems.world_systems import generator
from tests.helpers.entities import make_entity

pytestmark = pytest.mark.domain("progression")


def _body(current: float, largest: float = 100.0):
    return replace(make_entity(1, kind="goblin"), stamina=StaminaComponent(current=current, max_stamina=largest))


def _stamina(body, **update):
    after = ApplyPath._apply_entity_update(body, EntityUpdate(entity_id=body.id, **update))
    return after.stamina.current, after.stamina.max_stamina


@pytest.mark.parametrize("endurance, largest", [(5, 100.0), (15, 150.0), (3, 100.0)])
def test_the_largest_stamina_counts_endurance_above_five(endurance, largest):
    assert largest_stamina(endurance) == largest


def test_a_new_body_starts_full_at_its_largest_stamina():
    body = (V2EntityBuilder(1).attributes(endurance=15)
            .spawn_combat_stats_are_final(attribute_uses(), largest_stamina).build())

    assert (body.stamina.current, body.stamina.max_stamina) == (150.0, 150.0)


def test_a_larger_maximum_does_not_raise_current_stamina():
    assert _stamina(_body(40.0), attributes=AttributeUpdate(endurance_delta=10)) == (40.0, 150.0)


def test_a_smaller_maximum_cuts_current_stamina():
    assert _stamina(_body(90.0), attributes=AttributeUpdate(endurance_delta=-1)) == (90.0, 100.0)
    assert _stamina(_body(140.0, 150.0), attributes=AttributeUpdate()) == (100.0, 100.0)


def test_a_level_sets_the_new_maximum_and_fills_it():
    body = _body(20.0)
    level = IdentityUpdate(evolution_level_set=body.identity.evolution_level + 1)

    assert _stamina(body, identity=level, attributes=AttributeUpdate(endurance_delta=2)) == (110.0, 110.0)


def test_bodies_spawned_during_a_run_get_their_largest_stamina_from_the_rule(monkeypatch):
    monkeypatch.setattr(generator, "largest_stamina", lambda endurance: 130.0)
    spawner = generator.EntityGenerator(seed=1)
    bodies = [spawner.spawn_hero((1.0, 1.0)), spawner.spawn_monster((3.0, 1.0), species="wolf", occupation=None),
              spawner.spawn_magical_demonic_entity((5.0, 1.0)), spawner.spawn_goblin((7.0, 1.0))]

    assert [body.stamina.max_stamina for body in bodies] == [130.0] * 4

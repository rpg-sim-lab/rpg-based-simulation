"""A real compiled world, then a birth and a rising in it: every living body's kind resolves, and every staged body has a death age."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.life_stages import life_stages, require_species_row
from src.content.skills import natural_offers
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, PregnancyState
from src.core.updates import StateUpdate
from src.engine import risen
from src.engine.cadence import SystemCadence
from src.engine.risen import RisenService
from src.systems.world_systems.generator import EntityGenerator
from src.world import births
from src.world.births import BirthService
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.unit.world.test_births import _Catalog as _BirthCatalog
from tests.unit.world.test_risen import _Catalog as _RiseCatalog

SEED = 42
WORLD = "frontier_living_world"
TICK = 2430


@pytest.fixture
def certain(monkeypatch):
    birth_catalog, rise_catalog = births.get_catalog(), risen.get_catalog()
    monkeypatch.setattr(births, "get_catalog", lambda: _BirthCatalog(birth_catalog, 1.0))
    monkeypatch.setattr(risen, "get_catalog", lambda: _RiseCatalog(rise_catalog, 1.0))


def _check(bodies):
    assert bodies
    for body in bodies:
        require_species_row(body.kind, f"entity {body.id}")
        stages = life_stages(body.kind)
        assert body.lifecycle.max_age_ticks == (stages.death_ticks if stages else None), (body.id, body.kind)
        # The same places give a body the skills its kind offers, so a new one that forgets them fails here too.
        assert {offer.skill_id for offer in natural_offers(body.kind)} <= set(body.identity.learned_skills), (body.id, body.kind)


def test_compiled_born_and_risen_bodies_all_start_from_their_species_declaration(certain):
    spec, context = WorldRepository("data/worlds").load_world_with_context(WORLD)
    compiled, _ = WorldCompiler.compile(spec, seed=SEED, context=context)
    _check(list(compiled.entities.values()))
    assert any(natural_offers(body.kind) for body in compiled.entities.values())  # or the compiled founders' skills go unchecked

    humans = [e for _, e in sorted(compiled.entities.items()) if e.kind == "human"]
    mother, father, dead = humans[0], humans[1], humans[2]
    pregnancy = PregnancyState(father_entity_id=father.id, conceived_tick=30, due_tick=TICK, litter_size=1, father_gift=None)
    mother = dataclasses.replace(mother, lifecycle=dataclasses.replace(mother.lifecycle, pregnancy=pregnancy))
    dead = dataclasses.replace(dead, combat=dataclasses.replace(dead.combat, alive=False))
    corpse = CorpseState(id=1000000 + dead.id, original_entity_id=dead.id, position=dead.navigation.position, items=[], decay_tick=TICK + 300, gold=0)
    state = dataclasses.replace(compiled, tick=TICK, entities={**compiled.entities, mother.id: mother, dead.id: dead}, corpses={corpse.id: corpse})

    born = BirthService.process_births(state, EntityGenerator.for_state(state, StateUpdate())).entities_add
    risen_bodies = RisenService.process_rises(state, StateUpdate(), SystemCadence(), generator_for_state=EntityGenerator.for_state).entities_add

    _check(born)
    _check(risen_bodies)

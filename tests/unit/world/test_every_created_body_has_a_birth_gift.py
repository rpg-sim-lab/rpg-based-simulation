"""TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND: every way a body is made gives it the gift of its world seed and its number.

The sibling of ``test_every_created_body_has_a_start_of_life.py``. Four bodies in ten are not common, so a maker that leaves the gift out (None) or takes it from another
seed fails here. A campaign survivor is not rolled: tests/unit/domains/campaigns/test_carry_forward_birth_gift.py.
"""
from __future__ import annotations

import dataclasses

import pytest

from src.content_semantics.birth_talent import own_gift
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, PregnancyState
from src.core.updates import StateUpdate
from src.domains.campaigns.runner import SimulationAnalysisRunner
from src.domains.campaigns.schema import ActorDistribution, CampaignSpec
from src.engine import risen
from src.engine.cadence import SystemCadence
from src.engine.risen import RisenService
from src.entities.archetype_factory import EntitySpawnContext
from src.systems.world_systems.generator import EntityGenerator
from src.world import births
from src.world.births import BirthService
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.unit.world.test_births import _Catalog as _BirthCatalog
from tests.unit.world.test_risen import _Catalog as _RiseCatalog
from tests.unit.worldassembly.test_entity_spawner_legacy_guard import _profile

SEED = 42
WORLD = "frontier_living_world"
TICK = 2430

SPAWNS = {
    "hero": lambda g, s: g.spawn_hero((0.0, 0.0), state=s),
    "monster": lambda g, s: g.spawn_monster((0.0, 0.0), state=s, species="goblin", occupation="goblin_warrior"),
    "magical_demonic": lambda g, s: g.spawn_magical_demonic_entity((0.0, 0.0), state=s),
    "goblin": lambda g, s: g.spawn_goblin((0.0, 0.0), state=s),
}


@pytest.fixture
def certain(monkeypatch):
    birth_catalog, rise_catalog = births.get_catalog(), risen.get_catalog()
    monkeypatch.setattr(births, "get_catalog", lambda: _BirthCatalog(birth_catalog, 1.0))
    monkeypatch.setattr(risen, "get_catalog", lambda: _RiseCatalog(rise_catalog, 1.0))


def _check(bodies, seed=SEED):
    assert bodies
    for body in bodies:
        assert body.lifecycle.birth_gift == own_gift(seed, body.id, body.kind), (body.id, body.kind)


def test_compiled_born_and_risen_bodies_have_the_gift_of_their_number(certain):
    spec, context = WorldRepository("data/worlds").load_world_with_context(WORLD)
    compiled, _ = WorldCompiler.compile(spec, seed=SEED, context=context)
    _check(list(compiled.entities.values()))
    assert len({body.lifecycle.birth_gift.rank for body in compiled.entities.values()}) > 1

    humans = [e for _, e in sorted(compiled.entities.items()) if e.kind == "human"]
    mother, father, dead = humans[0], humans[1], humans[2]
    # Parents without a gift: the child is left with its own roll.
    pregnancy = PregnancyState(father_entity_id=father.id, conceived_tick=30, due_tick=TICK, litter_size=1, father_gift=None)
    mother = dataclasses.replace(mother, lifecycle=dataclasses.replace(mother.lifecycle, pregnancy=pregnancy, birth_gift=None))
    dead = dataclasses.replace(dead, combat=dataclasses.replace(dead.combat, alive=False))
    corpse = CorpseState(id=1000000 + dead.id, original_entity_id=dead.id, position=dead.navigation.position, items=[], decay_tick=TICK + 300, gold=0)
    state = dataclasses.replace(compiled, tick=TICK, entities={**compiled.entities, mother.id: mother, dead.id: dead}, corpses={corpse.id: corpse})

    _check(BirthService.process_births(state, EntityGenerator.for_state(state, StateUpdate())).entities_add)
    _check(RisenService.process_rises(state, StateUpdate(), SystemCadence(), generator_for_state=EntityGenerator.for_state).entities_add)


@pytest.mark.parametrize("name", sorted(SPAWNS))
def test_a_spawned_body_has_the_gift_of_the_world_seed(name):
    state = AuthoritativeState(tick=700, seed=SEED)
    _check([SPAWNS[name](EntityGenerator.for_state(state), state)])  # the world seed, not the generator's seed + tick


def test_the_old_guard_and_the_campaign_runner_give_a_gift():
    spawner = WorldEntitySpawner()
    guards = [spawner._spawn_legacy_guard(i, _profile(), EntitySpawnContext(position=(0.0, 0.0), population_id="p"), seed=SEED) for i in range(1, 21)]
    _check(guards)

    spec = CampaignSpec(campaign_id="c", seed=7, ticks=1, world_pack="w", actors=ActorDistribution(count=20, start_region="town", start_level=1))
    _check(list(SimulationAnalysisRunner()._initial_state(spec, None).entities.values()), seed=7)


def test_the_world_seed_decides_the_gift_of_a_number():
    ids = range(1, 21)
    assert [own_gift(SEED, i, "human") for i in ids] == [own_gift(SEED, i, "human") for i in ids]
    assert [own_gift(SEED, i, "human") for i in ids] != [own_gift(SEED + 1, i, "human") for i in ids]

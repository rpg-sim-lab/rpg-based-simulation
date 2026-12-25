"""A body born in the world carries its species' newborn archetype id, so once grown it answers an attack on its own as a compiled body of that archetype does, through the
real kernel (TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN). A child does not answer a reported attack.

A townsperson and a wolf. Each newborn comes out of the real births check; the scene then stages it where the compiled body stands, with that body's personality and navigation
(both are the individual's, not the archetype's). No shipped newborn archetype is weighted to clear the winner floor, so the test's own catalog gives both of them weight 1.

The fight is already on: the victim hit the orc the tick before. Without that the law refuses the orc's blow on a wild creature (appraisal alone decides for one), and nothing would be heard."""
import dataclasses
from functools import lru_cache

import pytest

from src.ai.life_stage import LifeStageService
from src.config.profiles import PROD_SMALL
from src.content.resolver import EntityArchetypeResolver
from src.content.warmup import ContentWarmupService
from src.core.state import LifeStage, PregnancyState
from src.engine.behavior_consumers import get_catalog
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.platform.rng import DeterministicRNG
from src.systems.lifecycle_systems.genetics import GeneticsSystem
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.mechanic_scenarios.test_town_answers_an_attack import _answering_target

SEED = 42
ATTACKER, VICTIM, HOLDER = 1, 2, 3
HOLDER_AT = (13.0, 0.0)  # beyond sight of the attacker, inside hearing
KINDS = {"townsperson": ("human", "town_council", "village_worker"), "wolf": ("wolf", "wild_beast_pack", "hungry_wolf")}


@pytest.fixture(autouse=True)
def weighted_newborn_archetypes(monkeypatch):
    """A kernel loads and installs its own catalog when it is built, so the weight is set on each catalog right after that."""
    warmup = ContentWarmupService.warmup

    def warmup_then_weigh(repo=None):
        warmup(repo)
        archetypes = get_catalog().entity_archetypes
        for _kind, _faction, archetype in KINDS.values():
            monkeypatch.setitem(archetypes, archetype, archetypes[archetype].model_copy(update={"defend_weight": 1.0}))

    monkeypatch.setattr(ContentWarmupService, "warmup", staticmethod(warmup_then_weigh))


@lru_cache(maxsize=None)
def _adult_age() -> int:
    """The first age the life-stage service calls ADULT, found by bisection so no boundary value is written here."""
    low, high = 0, 1
    while LifeStageService.get_stage_for_age(high) == LifeStage.CHILD:
        high *= 2
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if LifeStageService.get_stage_for_age(middle) == LifeStage.CHILD else (low, middle)
    return high


def _kernel(state):
    return Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                  executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _compiled(entity_id, archetype, position):
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(get_catalog()).resolve(archetype))
    return ArchetypeEntityFactory().build_entity(entity_id, contract, EntitySpawnContext(position=position), SEED)


def _born(who):
    """The first body the births check of a running kernel bears to a mother of `who` whose pregnancy is due."""
    kind, faction, archetype = KINDS[who]
    mother, father = (make_entity(i, kind=kind, pos=(float(i), 5.0), properties={"faction_id": faction, "archetype_id": archetype}) for i in (1, 2))
    pregnancy = PregnancyState(father_entity_id=2, conceived_tick=1, due_tick=2, litter_size=1, father_genetic_profile=GeneticsSystem.generate_profile_from_seed(2))
    mother = dataclasses.replace(mother, lifecycle=dataclasses.replace(mother.lifecycle, pregnancy=pregnancy))
    kernel = _kernel(make_state(entities=[mother, father], tick=29, seed=SEED, world_time=1200, next_entity_id=3))
    try:
        for _ in range(65):
            kernel.tick_once()
            born = [e for i, e in sorted(kernel._state.entities.items()) if i > 2]
            if born:
                return born[0]
    finally:
        kernel.shutdown()
    raise AssertionError("no birth: the scenario shows nothing")


def _placed(born, who, *, age_ticks, stage, keep_id=True):
    """The born body as HOLDER, standing where the compiled one would."""
    compiled = _compiled(HOLDER, KINDS[who][2], HOLDER_AT)
    properties = dict(born.identity.properties)
    if not keep_id:
        del properties["archetype_id"]
    identity = dataclasses.replace(born.identity, properties=properties, life_stage=stage, personality=compiled.identity.personality)
    return dataclasses.replace(born, id=HOLDER, identity=identity, navigation=compiled.navigation,
                               lifecycle=dataclasses.replace(born.lifecycle, age_ticks=age_ticks))


def _run(who, holder, ticks=60):
    """(the stages the holder had while working on an answer to the attack on the victim, whether it heard of the attack, its last stage)."""
    kind, faction, archetype = KINDS[who]
    orc = make_entity(ATTACKER, kind="orc", pos=(0.0, 0.0), hp=30, max_hp=30, atk=3, def_stat=0, readiness=100, attack_range=1,
                      properties={"faction_id": "orc_clan", "archetype_id": "orc_brute"})
    struck = dataclasses.replace(orc.combat, last_attacker_id=VICTIM, last_hit_tick=0, last_hit_damage=1, last_hit_attackers=(VICTIM,), last_hit_damages=(1,))
    orc = dataclasses.replace(orc, combat=struck, task=dataclasses.replace(orc.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": VICTIM}))
    kernel = _kernel(make_state(entities=[orc, _compiled(VICTIM, archetype, (1.0, 0.0)), holder], tick=1, seed=SEED, world_time=1200))
    answering, heard = [], False
    try:
        for _ in range(ticks):
            kernel.tick_once()
            body = kernel._state.entities[HOLDER]
            heard = heard or any(d.affected_id == VICTIM for d in body.cognition.memory.dangers)
            if _answering_target(body) is not None:
                answering.append(body.identity.life_stage)
        stage = kernel._state.entities[HOLDER].identity.life_stage
    finally:
        kernel.shutdown()
    return answering, heard, stage


@pytest.mark.parametrize("who", sorted(KINDS))
def test_a_grown_body_born_in_the_world_answers_as_a_compiled_one_does(who):
    born = _born(who)
    assert born.identity.properties["archetype_id"] == KINDS[who][2] and born.identity.life_stage == LifeStage.CHILD

    compiled_answering, compiled_heard, _ = _run(who, _compiled(HOLDER, KINDS[who][2], HOLDER_AT))
    grown_answering, grown_heard, _ = _run(who, _placed(born, who, age_ticks=_adult_age(), stage=LifeStage.ADULT))

    assert compiled_heard and compiled_answering, "the compiled body must answer, or this scenario shows nothing"
    assert grown_heard and grown_answering


@pytest.mark.parametrize("who", sorted(KINDS))
def test_control_the_same_grown_body_without_the_id_hears_and_does_not_answer(who):
    answering, heard, _ = _run(who, _placed(_born(who), who, age_ticks=_adult_age(), stage=LifeStage.ADULT, keep_id=False))
    assert heard and not answering


@pytest.mark.parametrize("who", sorted(KINDS))
def test_the_same_body_still_a_child_hears_and_does_not_answer(who):
    answering, heard, stage = _run(who, _placed(_born(who), who, age_ticks=0, stage=LifeStage.CHILD))
    assert stage == LifeStage.CHILD and heard and not answering


def test_a_pup_leaves_for_the_call_only_from_the_tick_it_is_adult():
    answering, heard, stage = _run("wolf", _placed(_born("wolf"), "wolf", age_ticks=_adult_age() - 15, stage=LifeStage.CHILD))
    assert heard and stage == LifeStage.ADULT
    assert answering and set(answering) == {LifeStage.ADULT}

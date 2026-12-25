"""A body born in the world carries its species' newborn archetype id, so once grown it answers an attack on its own as a compiled body of that archetype does, through the
real kernel (TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN). A child does not answer a reported attack.

A townsperson and a wolf. Each newborn comes out of the real births check; the scene then stages it where the compiled body stands, with that body's personality and navigation
(both are the individual's, not the archetype's). No shipped newborn archetype is weighted to clear the winner floor, so the test's own catalog gives both of them weight 1.

The fight is already on: the victim hit the orc the tick before. A body starts no fight without a reason, and this hit is the orc's."""
import dataclasses
from functools import lru_cache

import pytest

from src.ai.life_stage import LifeStageService
from src.cognition.common_knowledge import recognised_species
from src.content.resolver import EntityArchetypeResolver
from src.content.warmup import ContentWarmupService
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction
from src.core.self_model import LearnedRating
from src.core.state import LifeStage, PregnancyState
from src.core.strategic import GoalKind
from src.engine.behavior_consumers import get_catalog
from src.engine.own_land import aim_point
from src.engine.perceived_neighbours import perceived_neighbours
from src.engine.power_judgement import judge_power
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.progression.combat_xp import power_band
from src.systems.lifecycle_systems.genetics import GeneticsSystem
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario
from tests.mechanic_scenarios.test_town_answers_an_attack import _answering_target

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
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


def _compiled(entity_id, archetype, position):
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(get_catalog()).resolve(archetype))
    return ArchetypeEntityFactory().build_entity(entity_id, contract, EntitySpawnContext(position=position), SEED)


def _born(who):
    """The first body the births check of a running kernel bears to a mother of `who` whose pregnancy is due."""
    kind, faction, archetype = KINDS[who]
    mother, father = (make_entity(i, kind=kind, pos=(float(i), 5.0), properties={"faction_id": faction, "archetype_id": archetype}) for i in (1, 2))
    pregnancy = PregnancyState(father_entity_id=2, conceived_tick=1, due_tick=2, litter_size=1, father_genetic_profile=GeneticsSystem.generate_profile_from_seed(2))
    mother = dataclasses.replace(mother, lifecycle=dataclasses.replace(mother.lifecycle, pregnancy=pregnancy))

    def born(state):
        return [e for i, e in sorted(state.entities.items()) if i > 2]

    run = run_scenario(make_state(entities=[mother, father], tick=29, seed=SEED, world_time=1200, next_entity_id=3),
                       ticks=65, observe=born, until=lambda state: bool(born(state)), seed=SEED, flags=FLAGS)
    assert run.observed, "no birth: the scenario shows nothing"
    return run.observed[0]


def _placed(born, who, *, age_ticks, stage, keep_id=True):
    """The born body as HOLDER, standing where the compiled one would."""
    compiled = _compiled(HOLDER, KINDS[who][2], HOLDER_AT)
    properties = dict(born.identity.properties)
    if not keep_id:
        del properties["archetype_id"]
    identity = dataclasses.replace(born.identity, properties=properties, life_stage=stage, personality=compiled.identity.personality)
    return dataclasses.replace(born, id=HOLDER, identity=identity, navigation=compiled.navigation,
                               lifecycle=dataclasses.replace(born.lifecycle, age_ticks=age_ticks))


def _with_hit_record(body, opponent, *, dealt=0, taken=0):
    """`body` with the open fight a blow on tick 0 between it and `opponent` leaves."""
    record = FightRecord((FightOpponent(opponent.id, opponent.identity.evolution_level, power_band(opponent), dealt=dealt, taken=taken,
                                        species=recognised_species(opponent)),),
                         started_tick=0, last_blow_tick=0, own_level=body.identity.evolution_level, own_band=power_band(body))
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, fight_record=record))


def _run(who, holder, ticks=60, watch=lambda state: None):
    """(the stages the holder had while working on an answer to the attack on the victim, whether it heard of the attack, its last stage)."""
    kind, faction, archetype = KINDS[who]
    # A compiled brute, not a weak stub: under the one scored comparison a weaker body does not start on a body that could eat it, so a stub orc never attacks.
    orc = _compiled(ATTACKER, "orc_brute", (0.0, 0.0))
    victim = _compiled(VICTIM, archetype, (1.0, 0.0))
    struck = dataclasses.replace(orc.combat, last_attacker_id=VICTIM, last_hit_tick=0, last_hit_damage=1, last_hit_attackers=(VICTIM,), last_hit_damages=(1,))
    orc = dataclasses.replace(orc, combat=struck, task=dataclasses.replace(orc.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": VICTIM}))
    # A real blow opens the fight record on both bodies, so both sides of the hit are staged.
    orc, victim = _with_hit_record(orc, victim, taken=1), _with_hit_record(victim, orc, dealt=1)

    def seen(state):
        watch(state)
        body = state.entities[HOLDER]
        return (any(d.affected_id == VICTIM for d in body.cognition.memory.dangers), _answering_target(body) is not None, body.identity.life_stage)

    run = run_scenario(make_state(entities=[orc, victim, holder], tick=1, seed=SEED, world_time=1200),
                       ticks=ticks, observe=seen, trace=seen, seed=SEED, flags=FLAGS)
    answering = [stage for _, working, stage in run.trace if working]
    return answering, any(heard for heard, _, _ in run.trace), run.observed[2]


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


# Where the pup's round of this period goes: out of sight of the call (more than the target perception radius from both bodies) and inside hearing of it.
OUT_OF_SIGHT_POINT = (13.0, 5.0)


def _round_going_to(body, point):
    """`body` with its home set so that the point of its rounds it makes for now is `point`."""
    ax, ay = aim_point(body, 1)
    hx, hy = body.navigation.home_position
    moved = dataclasses.replace(body, navigation=dataclasses.replace(body.navigation, home_position=(hx + point[0] - ax, hy + point[1] - ay)))
    assert aim_point(moved, 1) == point
    return moved


def _young_wolf():
    return _placed(_born("wolf"), "wolf", age_ticks=_adult_age() - 15, stage=LifeStage.CHILD)


def _sees_the_attacker(state):
    return ATTACKER in {n.id for n in perceived_neighbours(state.entities[HOLDER], state, ENTITY_TARGET_PERCEPTION_RADIUS)}


def test_a_pup_leaves_for_the_call_only_from_the_tick_it_is_adult():
    saw_before_leaving, left = [], []

    def watch(state):
        if not left:
            saw_before_leaving.append(_sees_the_attacker(state))
            if _answering_target(state.entities[HOLDER]) is not None:
                left.append(state.tick)

    answering, heard, stage = _run("wolf", _round_going_to(_young_wolf(), OUT_OF_SIGHT_POINT), watch=watch)
    assert not any(saw_before_leaving), "the call must be heard, not seen"
    assert heard and stage == LifeStage.ADULT
    assert answering and set(answering) == {LifeStage.ADULT}


def _having_learned_orcs_are_weak(body):
    """`body` with the belief a won encounter writes; nothing else of the body or the scene differs."""
    rating = LearnedRating(aspect="danger", subject="orc", outcome="killed", tick=0, level="low")
    knowledge = dataclasses.replace(body.self_model.knowledge, learned={**body.self_model.knowledge.learned, rating.key: rating})
    return dataclasses.replace(body, self_model=dataclasses.replace(body.self_model, knowledge=knowledge))


def _goes(body):
    """True when `body` is going for the attacker: an engage project, an answer to the report, or a blow it holds on it."""
    project = body.strategic.projects.get(body.strategic.current_project_id or "")
    held = body.task.held_intent
    striking = held is not None and held.action == HeldAction.STRIKE and held.subject is not None and ATTACKER in held.subject.ids
    return (project is not None and project.kind == GoalKind.COMBAT_ENGAGE) or _answering_target(body) is not None or striking


@pytest.mark.parametrize("believes_it_can_win", [False, True], ids=["a_stronger_attacker", "one_it_believes_it_can_beat"])
def test_a_grown_pup_whose_round_brought_it_in_sight_of_the_attacker_weighs_its_strength(believes_it_can_win):
    """Where its round took it as a child it sees the attacker: the walk changes what it knows (seen, not only heard), not whether it cares.
    Read until the first blow on the pup, so that fighting back is not read as going."""
    seen = []

    def watch(state):
        body = state.entities[HOLDER]
        if body.identity.life_stage == LifeStage.ADULT and body.combat.hp == body.combat.max_hp:
            seen.append((_sees_the_attacker(state), judge_power(body, state.entities[ATTACKER], state).can_overcome, _goes(body)))

    young = _young_wolf()
    _, heard, stage = _run("wolf", _having_learned_orcs_are_weak(young) if believes_it_can_win else young, watch=watch)
    assert heard and stage == LifeStage.ADULT and seen and seen[0][0], "the walk must end in sight of the attacker"
    assert seen[0][1] is believes_it_can_win
    assert any(goes for _, _, goes in seen) is believes_it_can_win

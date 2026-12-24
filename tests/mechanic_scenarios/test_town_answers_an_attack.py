"""An orc brute hits a shopkeeper in town and the guards in earshot come, through the real kernel
(TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, step A).

Nothing forces a guard: it hears or sees, holds a report, and its own scoring decides."""
import dataclasses

import pytest

from src.config.profiles import PROD_SMALL
from src.content.resolver import EntityArchetypeResolver
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.engine.behavior_consumers import get_catalog
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import judge_power
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.platform.rng import DeterministicRNG
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor

SEED = 42
ATTACKER, SHOPKEEPER, NEAR, MID, FAR = 1, 2, 3, 4, 5
START = {ATTACKER: 0, SHOPKEEPER: 1, NEAR: 13, MID: 16, FAR: 40}


def _body(i, kind, faction, archetype, hp, atk, def_stat):
    return make_entity(i, kind=kind, pos=(float(START[i]), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _world():
    """Each body carries its archetype's compiled numbers."""
    entities = [
        _body(ATTACKER, "orc", "orc_clan", "orc_brute", 150, 18, 5),
        _body(SHOPKEEPER, "human", "town_council", "village_worker", 100, 10, 0),
        *(_body(i, "human", "town_council", "frontier_guard", 120, 12, 4) for i in (NEAR, MID, FAR)),
    ]
    return make_state(entities=entities, tick=1, seed=SEED, world_time=1200)


def _run(ticks: int = 40):
    kernel = Kernel(profile=PROD_SMALL, state=_world(), rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    first, closest, reported = {}, {}, {}
    try:
        for _ in range(ticks):
            kernel.tick_once()
            for i, entity in kernel._state.entities.items():
                if entity.cognition.memory.dangers:
                    first.setdefault(i, entity.cognition.memory.dangers[0])
                    reported.setdefault(i, set()).update(d.affected_id for d in entity.cognition.memory.dangers)
                closest[i] = min(closest.get(i, entity.navigation.position[0]), entity.navigation.position[0])
        shopkeeper = kernel._state.entities[SHOPKEEPER].combat
    finally:
        kernel.shutdown()
    return first, closest, reported, (shopkeeper.alive, shopkeeper.hp, shopkeeper.last_attacker_id)


def test_guards_in_earshot_hold_a_report_and_walk_towards_it_and_a_far_one_does_not():
    state = _world()
    assert judge_power(state.entities[ATTACKER], state.entities[SHOPKEEPER], state).can_overcome, "the attacker must judge it can beat the shopkeeper, or it never starts the fight"

    first, closest, reported, (alive, hp, last_attacker) = _run()

    assert alive and hp < 100 and last_attacker == ATTACKER, "the attacker must really hit the shopkeeper, or this scenario shows nothing"
    assert {NEAR, MID} <= set(first), "the guards within earshot must learn of the attack"
    assert SHOPKEEPER in reported[NEAR] and SHOPKEEPER in reported[MID], "the report must be about the shopkeeper being attacked"
    assert FAR not in first
    assert ATTACKER not in first and SHOPKEEPER not in first
    assert closest[NEAR] < START[NEAR] and closest[MID] < START[MID]


def _region_world():
    """The same fight in a real town region: sandbox_world's compiled regions and tiles, its bodies replaced by five built bodies on the open row y=25."""
    spec, context = WorldRepository("data/worlds").load_world_with_context("sandbox_world")
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    placed = {ATTACKER: (18, 25), SHOPKEEPER: (19, 25), NEAR: (31, 25), MID: (34, 25), FAR: (40, 10)}
    assert set(placed.values()) <= state.town_tiles - state.blocked_tiles, "the scene must stand on open town tiles"
    kinds = {ATTACKER: "orc_brute", SHOPKEEPER: "village_worker", NEAR: "frontier_guard", MID: "frontier_guard", FAR: "frontier_guard"}
    bodies = {i: ArchetypeEntityFactory().build_entity(i, resolved_archetype_to_contract(EntityArchetypeResolver(get_catalog()).resolve(kinds[i])),
                                                      EntitySpawnContext(position=(float(x), float(y))), SEED) for i, (x, y) in placed.items()}
    return dataclasses.replace(state, entities=bodies, tick=1, world_time=1200, groups={}, camps={}, home_storage={}, town_entity_ids=set(placed),
                               pending_information_responses=[], pending_self_model_information_events=[], _spatial_grid_cache=None,
                               _readonly_cache=None, _readonly_entities_cache=None, _region_list_cache=None, _occupancy_map_cache=None)


def _run_region(state, ticks: int = 80):
    """(anyone reported, closest distance to the shopkeeper's tile, whether the shopkeeper was hit, each near guard's first report)."""
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    reported, closest, hit_by_attacker, first_report = {}, {}, False, {}
    try:
        for _ in range(ticks):
            kernel.tick_once()
            entities = kernel._state.entities
            hit_by_attacker = hit_by_attacker or ATTACKER in (entities[SHOPKEEPER].combat.last_hit_attackers or ())
            for i, entity in entities.items():
                reported.setdefault(i, set()).update(d.affected_id for d in entity.cognition.memory.dangers)
                closest[i] = min(closest.get(i, 1e9), abs(entity.navigation.position[0] - 19) + abs(entity.navigation.position[1] - 25))
                if i in (NEAR, MID) and i not in first_report and entity.cognition.memory.dangers:
                    report, here = entity.cognition.memory.dangers[0], entity.navigation.position
                    away = tuple(abs(here[0] - entities[o].navigation.position[0]) + abs(here[1] - entities[o].navigation.position[1]) for o in (SHOPKEEPER, ATTACKER))
                    first_report[i] = (report.first_tick, report.affected_id, *away)
                    print(f"FIRST_REPORT guard={i} tick={report.first_tick} affected={report.affected_id} d_shopkeeper={away[0]} d_attacker={away[1]}")
    finally:
        kernel.shutdown()

    return reported, closest, hit_by_attacker, first_report


def test_in_a_real_town_region_the_guards_hear_and_come():
    """Says nothing about the guards striking: they do not (known limit on the ticket)."""
    reported, closest, hit_by_attacker, first_report = _run_region(_region_world())

    assert hit_by_attacker, "the attacker must really hit the shopkeeper, or this scenario shows nothing"
    assert {NEAR, MID} <= set(first_report), "no report at all: a guard within earshot never learnt of any danger"
    for guard in (NEAR, MID):
        _tick, _affected, d_shopkeeper, d_attacker = first_report[guard]
        assert min(d_shopkeeper, d_attacker) > ENTITY_TARGET_PERCEPTION_RADIUS, "the first report must come from beyond sight, so only hearing explains it"
    assert SHOPKEEPER in reported[NEAR] and SHOPKEEPER in reported[MID]
    assert not reported[FAR]
    assert closest[NEAR] < 12 and closest[MID] < 15, "both guards walk towards the shopkeeper's tile"


def test_control_with_no_attacker_nobody_reports_and_the_guards_do_not_come():
    """The same scene without the orc: what the test above asserts comes from the attack, not from the guards' own routine."""
    world = _region_world()
    calm = dataclasses.replace(world, entities={i: body for i, body in world.entities.items() if i != ATTACKER}, town_entity_ids=set(world.town_entity_ids) - {ATTACKER})

    reported, closest, hit_by_attacker, first_report = _run_region(calm)

    assert not hit_by_attacker and not first_report and not any(reported.values())
    assert closest[NEAR] >= 12 and closest[MID] >= 15, closest


def test_the_answer_is_deterministic():
    assert _run() == _run()

"""An orc brute hits a shopkeeper in town and the guards in earshot come, through the real kernel
(TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, step A).

Nothing forces a guard: it hears or sees, holds a report, and its own scoring decides."""
import dataclasses

import pytest

from src.config.profiles import PROD_SMALL
from src.content.resolver import EntityArchetypeResolver
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.danger_report_objective import is_report_objective, report_target_id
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


def _without_attacker(world):
    return dataclasses.replace(world, entities={i: body for i, body in world.entities.items() if i != ATTACKER}, town_entity_ids=set(world.town_entity_ids) - {ATTACKER})


def _answering_target(entity):
    """The target of the answering objective the body is working on now, or None."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id)
    objective = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return objective.target if objective is not None and is_report_objective(project, objective) else None


def _run(world=None, ticks: int = 40):
    """(first report per body, who each report was about, the shopkeeper's end state, per body: answering objectives' subjects, per body: tick -> distance to the shopkeeper's tile)."""
    kernel = Kernel(profile=PROD_SMALL, state=world or _world(), rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    first, reported, answered, distance = {}, {}, {}, {}
    try:
        for _ in range(ticks):
            kernel.tick_once()
            tick = kernel._state.tick
            for i, entity in kernel._state.entities.items():
                if entity.cognition.memory.dangers:
                    first.setdefault(i, tick)
                    reported.setdefault(i, set()).update(d.affected_id for d in entity.cognition.memory.dangers)
                target = _answering_target(entity)
                if target is not None:
                    answered.setdefault(i, set()).update(d.affected_id for d in entity.cognition.memory.dangers if report_target_id(d) == target)
                distance.setdefault(i, {})[tick] = abs(entity.navigation.position[0] - START[SHOPKEEPER]) + abs(entity.navigation.position[1])
        shopkeeper = kernel._state.entities[SHOPKEEPER].combat
    finally:
        kernel.shutdown()
    return first, reported, (shopkeeper.alive, shopkeeper.hp, shopkeeper.last_attacker_id), answered, distance


def test_guards_in_earshot_answer_the_attack_and_close_on_it_and_a_far_one_does_not():
    """Compared with the same scene without the orc, so the answer and the approach come from the attack."""
    state = _world()
    assert judge_power(state.entities[ATTACKER], state.entities[SHOPKEEPER], state).can_overcome, "the attacker must judge it can beat the shopkeeper, or it never starts the fight"

    first, reported, (alive, hp, last_attacker), answered, distance = _run()
    calm_first, _reported, _shopkeeper, calm_answered, calm_distance = _run(_without_attacker(_world()))

    assert alive and hp < 100 and last_attacker == ATTACKER, "the attacker must really hit the shopkeeper, or this scenario shows nothing"
    assert {NEAR, MID} <= set(first), "the guards within earshot must learn of the attack"
    assert SHOPKEEPER in reported[NEAR] and SHOPKEEPER in reported[MID], "the report must be about the shopkeeper being attacked"
    assert FAR not in first
    # The shopkeeper may learn of an attack on another body (a guard that steps beside the orc is struck in front of it), never of the attack on itself.
    assert ATTACKER not in first and SHOPKEEPER not in reported.get(SHOPKEEPER, set())
    assert SHOPKEEPER in answered.get(NEAR, set()) and SHOPKEEPER in answered.get(MID, set()), "each guard takes up the answer to the attack on the shopkeeper"
    assert not calm_first and not calm_answered, "without the attacker nobody reports and nobody answers"
    for guard in (NEAR, MID):
        after = [(distance[guard][t], calm_distance[guard][t]) for t in distance[guard] if t > first[guard]]
        assert all(with_attack <= without for with_attack, without in after), "after its first report the guard is never farther than without the attack"
        assert any(with_attack < without for with_attack, without in after), "and it gets closer"


def _region_world():
    """The same fight in a real town region: sandbox_world's compiled regions and tiles, its bodies replaced by five built bodies on the open row y=25. The orc and the
    shopkeeper are walled in side by side, so that where the blows land does not depend on how a body flees.

    The orc starts holding an ATTACK task on the shopkeeper, which the action phase carries out: walled in, its own tactical pass only ever chooses a safety retreat."""
    spec, context = WorldRepository("data/worlds").load_world_with_context("sandbox_world")
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    placed = {ATTACKER: (19, 25), SHOPKEEPER: (20, 25), NEAR: (31, 25), MID: (34, 25), FAR: (40, 10)}
    walls = {(18, 25), (19, 24), (19, 26), (20, 24), (20, 26), (21, 25)}
    assert set(placed.values()) | walls <= state.town_tiles - state.blocked_tiles, "the scene, walls included, must stand on open town tiles"
    assert not walls & set(placed.values()), "no body may stand on a wall"
    for i, other in ((ATTACKER, SHOPKEEPER), (SHOPKEEPER, ATTACKER)):
        x, y = placed[i]
        assert {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} <= walls | {placed[other]}, "neither of the two may be able to step away"
    kinds = {ATTACKER: "orc_brute", SHOPKEEPER: "village_worker", NEAR: "frontier_guard", MID: "frontier_guard", FAR: "frontier_guard"}
    bodies = {i: ArchetypeEntityFactory().build_entity(i, resolved_archetype_to_contract(EntityArchetypeResolver(get_catalog()).resolve(kinds[i])),
                                                      EntitySpawnContext(position=(float(x), float(y))), SEED) for i, (x, y) in placed.items()}
    orc = bodies[ATTACKER]
    bodies[ATTACKER] = dataclasses.replace(orc, task=dataclasses.replace(orc.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": SHOPKEEPER}))
    halls_gone = {i: b for i, b in state.buildings.items() if b.kind != "town_hall"}  # a hall offers a body work, and the far guard would walk into earshot for it
    return dataclasses.replace(state, buildings=halls_gone, entities=bodies, blocked_tiles=state.blocked_tiles | walls, tick=1, world_time=1200, groups={}, camps={}, home_storage={}, town_entity_ids=set(placed),
                               pending_information_responses=[], pending_self_model_information_events=[], _spatial_grid_cache=None,
                               _readonly_cache=None, _readonly_entities_cache=None, _region_list_cache=None, _occupancy_map_cache=None)


def _run_region(state, ticks: int = 80):
    """(anyone reported, anyone working on an answering objective, whether the shopkeeper was hit, each near guard's first report)."""
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    reported, answering, hit_by_attacker, first_report = {}, set(), False, {}
    try:
        for _ in range(ticks):
            kernel.tick_once()
            entities = kernel._state.entities
            hit_by_attacker = hit_by_attacker or ATTACKER in (entities[SHOPKEEPER].combat.last_hit_attackers or ())
            for i, entity in entities.items():
                reported.setdefault(i, set()).update(d.affected_id for d in entity.cognition.memory.dangers)
                if _answering_target(entity) is not None:
                    answering.add(i)
                if i in (NEAR, MID) and i not in first_report and entity.cognition.memory.dangers:
                    report, here = entity.cognition.memory.dangers[0], entity.navigation.position
                    away = tuple(abs(here[0] - entities[o].navigation.position[0]) + abs(here[1] - entities[o].navigation.position[1]) for o in (SHOPKEEPER, ATTACKER))
                    first_report[i] = (report.first_tick, report.affected_id, *away)
                    print(f"FIRST_REPORT guard={i} tick={report.first_tick} affected={report.affected_id} d_shopkeeper={away[0]} d_attacker={away[1]}")
    finally:
        kernel.shutdown()

    return reported, answering, hit_by_attacker, first_report


def test_in_a_real_town_region_the_guards_hear():
    """Hearing only. Nothing is asserted about walking: these guards walk toward the shopkeeper's side of town on their own routine, with or without the attack."""
    reported, _answering, hit_by_attacker, first_report = _run_region(_region_world(), ticks=20)  # before the far guard, 35 tiles off, can walk into earshot on its own routine

    assert hit_by_attacker, "the attacker must really hit the shopkeeper, or this scenario shows nothing"
    assert {NEAR, MID} <= set(first_report), "no report at all: a guard within earshot never learnt of any danger"
    for guard in (NEAR, MID):
        _tick, _affected, d_shopkeeper, d_attacker = first_report[guard]
        assert min(d_shopkeeper, d_attacker) > ENTITY_TARGET_PERCEPTION_RADIUS, "the first report must come from beyond sight, so only hearing explains it"
    assert SHOPKEEPER in reported[NEAR] and SHOPKEEPER in reported[MID]
    assert not reported[FAR]


def test_control_with_no_attacker_nobody_reports_and_nobody_answers():
    """The same scene without the orc: the reports the test above asserts come from the attack. The guards' walking is not compared, as their own routine takes them that way."""
    reported, answering, hit_by_attacker, first_report = _run_region(_without_attacker(_region_world()))

    assert not hit_by_attacker and not first_report and not any(reported.values()) and not answering


def test_the_answer_is_deterministic():
    assert _run() == _run()

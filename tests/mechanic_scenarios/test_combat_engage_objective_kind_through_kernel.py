"""A won ``COMBAT_ENGAGE`` goal reaches the project as a ``DEFEAT_ENEMY`` objective, through the real pipeline
(TCK-20261002-GOAL-WINNER-CONSUMPTION-DISCARDS-DECIDED-OBJECTIVE-KIND, test_plan.md T3/T4).

World: ``mechanic_scenario_combat_judgement_withdrawal`` -- goblin_warband vs orc_clan, which the content
catalog calls hostile, two tiles apart. Before the fix the same run materialised these objectives as
``reach_location``; the resolver is never consulted on this path, so only a real ``Kernel.tick_once()`` proves
the wiring.

Deliberately NOT asserted here: that a decision-path attack resolves. Measured on this world, 300 ticks: the
two entities are tactically evaluated twice and then chase each other's last position without ever attacking.
That is ``TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES`` (entity id used as
a fixed-point target), which this ticket's plan forbids fixing here.
"""
import os
from dataclasses import replace

from src.config.profiles import PROD_SMALL
from src.core.strategic import ObjectiveKind
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.scenario import empty_inventories

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
SEED = 42


def _equal_and_met(state):
    """Body 1 is given body 2's fighting numbers, and each has met the other, so each judges its foe equal."""
    one, two = state.entities[1], state.entities[2]
    one = replace(one, combat=replace(one.combat, hp=two.combat.hp, max_hp=two.combat.max_hp, atk=two.combat.atk, def_stat=two.combat.def_stat))
    bodies = dict(state.entities)
    for body, other_id in ((one, 2), (two, 1)):
        met = OpponentModel(subject_key=opponent_subject_key(other_id), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
        memory = body.cognition.memory
        stats = {**memory.combat.opponent_stats, met.subject_key: met}
        bodies[body.id] = replace(body, cognition=replace(body.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats=stats))))
    return replace(state, entities=bodies)


def _run(ticks: int):
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context(WORLD_ID)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    # The scenario stages two fighters with nothing in their packs; since inventory profiles are applied at compile (owner decision 34)
    # they would otherwise carry their profile coin and items. Staging only, no assertion changed.
    state = _equal_and_met(empty_inventories(state))
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True, "no_replay": True}, executor=LocalSequentialExecutor())
    objectives = {}
    answered = False  # body 1, once struck, issued a swing at body 2
    try:
        for _ in range(ticks):
            kernel.tick_once()
            first = kernel._state.entities[1]
            if 2 in first.combat.last_hit_attackers and first.task.payload.get("action") in ("ATTACK", "SKILL") and first.task.payload.get("target_id") == 2:
                answered = True
            for entity in kernel._state.entities.values():
                for project in entity.strategic.projects.values():
                    if str(getattr(project.kind, "value", project.kind)) == "combat_engage":
                        for obj in project.objectives:
                            objectives[(entity.id, obj.id)] = (obj.kind, str(obj.target))
    finally:
        kernel.shutdown()
    return objectives, answered


def test_won_combat_engage_materialises_a_defeat_enemy_objective_targeting_the_hostile():
    objectives, answered = _run(40)

    assert objectives, "COMBAT_ENGAGE must win for a catalog-hostile pair"
    assert {kind for kind, _ in objectives.values()} == {ObjectiveKind.DEFEAT_ENEMY}
    # An equal foe is always taken, so each takes up the other.
    assert {(eid, target) for (eid, _), (_, target) in objectives.items()} == {(1, "2"), (2, "1")}
    assert answered, "the struck body answers by a strike"


def test_objective_materialisation_is_deterministic():
    assert _run(40) == _run(40)
